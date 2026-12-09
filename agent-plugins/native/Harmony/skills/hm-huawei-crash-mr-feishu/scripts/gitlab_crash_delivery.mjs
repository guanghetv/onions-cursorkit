#!/usr/bin/env node

import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { loadLocalConfig } from './local_config.mjs';

const METADATA_PREFIX = 'AGC_CRASH_META';

loadLocalConfig();

function keychainToken() {
  try {
    const args = ['find-generic-password', '-s', 'YCMathHarmony GitLab Token'];
    if (process.env.USER) args.push('-a', process.env.USER);
    args.push('-w');
    return execFileSync('security', args, {
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
  } catch (_) {
    return '';
  }
}

export function metadataComment(issueId, observedVersion) {
  return `<!-- ${METADATA_PREFIX} ${JSON.stringify({
    issueId: String(issueId || ''),
    observedVersion: String(observedVersion || ''),
  })} -->`;
}

export function parseMetadata(description) {
  const pattern = new RegExp(`<!--\\s*${METADATA_PREFIX}\\s+(\\{.*?\\})\\s*-->`, 'gs');
  for (const match of String(description || '').matchAll(pattern)) {
    try {
      const value = JSON.parse(match[1]);
      if (value && typeof value === 'object') return value;
    } catch (_) {}
  }
  return null;
}

function commitFromMr(mr) {
  return String(mr.merge_commit_sha || mr.squash_commit_sha || '');
}

function gitContainsCommit(repo, commit, ref) {
  if (!repo || !commit || !ref) return false;
  try {
    execFileSync('git', ['-C', repo, 'merge-base', '--is-ancestor', commit, ref], {
      stdio: 'ignore',
    });
    return true;
  } catch (_) {
    return false;
  }
}

function legacyMatches(mr, issue) {
  const description = String(mr.description || '');
  return Boolean(
    issue.title &&
      issue.version &&
      description.includes(String(issue.title)) &&
      description.includes(String(issue.version)),
  );
}

function crashBranchPrefix(issue) {
  const raw = String(issue.title || issue.id || '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 32);
  return raw ? `fix/huawei-crash/${raw}-` : '';
}

function legacySourceBranchMatches(mr, issue) {
  const prefix = crashBranchPrefix(issue);
  return Boolean(prefix && String(mr.source_branch || '').startsWith(prefix));
}

export function classifyDeliveryState(mrs, issue, options = {}) {
  const matches = [];
  for (const mr of mrs) {
    const metadata = parseMetadata(mr.description);
    const metadataMatches =
      metadata &&
      issue.id &&
      String(metadata.issueId || '') === String(issue.id);
    const legacyDescriptionMatch = !metadata && legacyMatches(mr, issue);
    const legacyBranchMatch = !metadata && legacySourceBranchMatches(mr, issue);
    const legacyMatch = legacyDescriptionMatch || legacyBranchMatch;
    if (!metadataMatches && !legacyMatch) continue;
    matches.push({
      mr,
      matchedBy: metadataMatches
        ? 'metadata'
        : legacyBranchMatch
          ? 'legacy-source-branch'
          : 'legacy-description',
      observedVersion:
        metadata?.observedVersion ||
        (legacyDescriptionMatch ? issue.version || '' : ''),
    });
  }

  const opened = matches.find(({ mr }) => mr.state === 'opened');
  if (opened) {
    return {
      skip: true,
      status: 'in_progress',
      mrUrl: opened.mr.web_url || '',
      mrIid: opened.mr.iid,
      matchedBy: opened.matchedBy,
      observedVersion: opened.observedVersion,
    };
  }

  const merged = matches.find(
    ({ mr, observedVersion }) =>
      mr.state === 'merged' && String(observedVersion) === String(issue.version || ''),
  );
  if (merged) {
    return {
      skip: true,
      status: 'merged_waiting_release',
      mrUrl: merged.mr.web_url || '',
      mrIid: merged.mr.iid,
      matchedBy: merged.matchedBy,
      observedVersion: merged.observedVersion,
    };
  }

  const targetRef = options.target ? `refs/remotes/origin/${options.target}` : '';
  const containsCommit =
    options.containsCommit ||
    ((commit, ref) => gitContainsCommit(options.gitRepo, commit, ref));
  if (targetRef && options.onlineRef) {
    const mergedAfterOnlineRelease = matches.find(({ mr }) => {
      if (mr.state !== 'merged') return false;
      const commit = commitFromMr(mr);
      return (
        commit &&
        containsCommit(commit, targetRef) &&
        !containsCommit(commit, options.onlineRef)
      );
    });
    if (mergedAfterOnlineRelease) {
      return {
        skip: true,
        status: 'merged_waiting_release',
        mrUrl: mergedAfterOnlineRelease.mr.web_url || '',
        mrIid: mergedAfterOnlineRelease.mr.iid,
        matchedBy: mergedAfterOnlineRelease.matchedBy,
        observedVersion: mergedAfterOnlineRelease.observedVersion,
        detectedBy: 'merged-in-target-not-online',
      };
    }
  }

  return { skip: false, status: 'unprocessed' };
}

export async function gitlabGetAll(api, token, endpoint, fetchImpl = fetch) {
  const output = [];
  let page = '1';
  for (let requestCount = 0; requestCount < 100; requestCount++) {
    const url = new URL(`${api}${endpoint}`);
    url.searchParams.set('page', page);
    const response = await fetchImpl(url, {
      headers: { 'PRIVATE-TOKEN': token },
    });
    const text = await response.text();
    if (!response.ok) {
      throw new Error(`GitLab API ${response.status}: ${text.slice(0, 500)}`);
    }
    const batch = JSON.parse(text);
    if (!Array.isArray(batch)) {
      throw new Error('GitLab API pagination expected an array response');
    }
    output.push(...batch);
    const nextPage = response.headers.get('x-next-page') || '';
    if (!nextPage) return output;
    page = nextPage;
  }
  throw new Error('GitLab API pagination exceeded 100 pages');
}

export async function queryDeliveryState({ project, target, issue, gitRepo, onlineRef }) {
  const token = process.env.GITLAB_TOKEN || keychainToken();
  if (!token) throw new Error('configure GITLAB_TOKEN or macOS Keychain');
  const scheme = process.env.GITLAB_SCHEME || 'https';
  const host = process.env.GITLAB_HOST || 'gitlab.yc345.tv';
  const api = `${scheme}://${host}/api/v4`;
  const encodedProject = encodeURIComponent(project);
  const searchTerms = [...new Set([issue.id, issue.title].filter(Boolean).map(String))];
  const byIid = new Map();

  for (const search of searchTerms) {
    const params = new URLSearchParams({
      scope: 'all',
      state: 'all',
      per_page: '100',
      search,
    });
    if (target) params.set('target_branch', target);
    const batch = await gitlabGetAll(
      api,
      token,
      `/projects/${encodedProject}/merge_requests?${params}`,
    );
    for (const mr of batch) byIid.set(mr.iid, mr);
  }

  const branchPrefix = crashBranchPrefix(issue);
  if (branchPrefix) {
    const branchParams = new URLSearchParams({
      search: branchPrefix,
      per_page: '100',
    });
    const branches = (await gitlabGetAll(
      api,
      token,
      `/projects/${encodedProject}/repository/branches?${branchParams}`,
    )).filter((branch) => String(branch.name || '').startsWith(branchPrefix));
    for (const branch of branches) {
      const params = new URLSearchParams({
        scope: 'all',
        state: 'all',
        per_page: '100',
        source_branch: branch.name,
      });
      if (target) params.set('target_branch', target);
      const batch = await gitlabGetAll(
        api,
        token,
        `/projects/${encodedProject}/merge_requests?${params}`,
      );
      for (const mr of batch) byIid.set(mr.iid, mr);
    }
  }

  return classifyDeliveryState([...byIid.values()], issue, {
    gitRepo,
    target,
    onlineRef,
  });
}

function parseArgs(argv) {
  const args = {
    command: '',
    project: '',
    target: '',
    issueId: '',
    title: '',
    version: '',
  };
  args.command = argv[0] || '';
  for (let index = 1; index < argv.length; index++) {
    const value = argv[index];
    if (value === '--project') args.project = argv[++index] || '';
    else if (value === '--target') args.target = argv[++index] || '';
    else if (value === '--issue-id') args.issueId = argv[++index] || '';
    else if (value === '--title') args.title = argv[++index] || '';
    else if (value === '--version') args.version = argv[++index] || '';
    else throw new Error(`unknown argument: ${value}`);
  }
  return args;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.command === 'metadata') {
    if (!args.issueId || !args.version) throw new Error('--issue-id and --version are required');
    console.log(metadataComment(args.issueId, args.version));
    return;
  }
  if (args.command === 'check') {
    if (!args.project || (!args.issueId && !args.title) || !args.version) {
      throw new Error('--project, --version and --issue-id or --title are required');
    }
    const result = await queryDeliveryState({
      project: args.project,
      target: args.target,
      issue: {
        id: args.issueId,
        title: args.title,
        version: args.version,
      },
    });
    console.log(JSON.stringify(result));
    return;
  }
  throw new Error('command must be check or metadata');
}

if (process.argv[1] && fs.realpathSync(path.resolve(process.argv[1])) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  main().catch((error) => {
    console.error(`ERROR: ${error.message}`);
    process.exit(2);
  });
}
