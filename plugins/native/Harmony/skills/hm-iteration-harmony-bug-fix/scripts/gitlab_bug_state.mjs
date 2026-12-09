#!/usr/bin/env node

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import process from 'node:process';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { loadLocalConfig } from './local_config.mjs';

const META_PREFIX = 'ITERATION_BUG_META';

export function metadataComment(projectKey, bugId, targetBranch) {
  return `<!-- ${META_PREFIX} ${JSON.stringify({
    projectKey: String(projectKey || ''),
    bugId: String(bugId || ''),
    targetBranch: String(targetBranch || ''),
  })} -->`;
}

export function parseMetadata(description) {
  const pattern = new RegExp(`<!--\\s*${META_PREFIX}\\s+(\\{.*?\\})\\s*-->`, 'gs');
  for (const match of String(description || '').matchAll(pattern)) {
    try {
      const value = JSON.parse(match[1]);
      if (value && typeof value === 'object') return value;
    } catch {}
  }
  return null;
}

export function classifyBugState(mrs, { projectKey = '', bugId = '', targetBranch = '' }) {
  const matches = mrs.filter((mr) => {
    const meta = parseMetadata(mr.description);
    return (
      meta &&
      String(meta.bugId || '') === String(bugId) &&
      (!projectKey || String(meta.projectKey || '') === String(projectKey)) &&
      (!targetBranch || String(meta.targetBranch || '') === String(targetBranch))
    );
  });
  const opened = matches.find((mr) => mr.state === 'opened');
  if (opened) {
    return {
      skip: true,
      status: 'in_progress',
      mrUrl: opened.web_url || '',
      sourceBranch: opened.source_branch || '',
      targetBranch: opened.target_branch || '',
    };
  }
  const merged = matches.find((mr) => mr.state === 'merged');
  if (merged) {
    return {
      skip: true,
      status: 'merged',
      mrUrl: merged.web_url || '',
      mergeCommit: merged.merge_commit_sha || merged.squash_commit_sha || '',
      sourceBranch: merged.source_branch || '',
      targetBranch: merged.target_branch || '',
    };
  }
  return { skip: false, status: 'unprocessed' };
}

function keychainToken() {
  try {
    const args = ['find-generic-password', '-s', 'YCMathHarmony GitLab Token'];
    if (process.env.USER) args.push('-a', process.env.USER);
    args.push('-w');
    return execFileSync('security', args, {
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
  } catch {
    return '';
  }
}

function glabToken(host) {
  for (const args of [
    ['auth', 'token', '-h', host],
    ['auth', 'token', '--hostname', host],
  ]) {
    try {
      const token = execFileSync('glab', args, {
        encoding: 'utf8',
        stdio: ['ignore', 'pipe', 'ignore'],
      }).trim();
      if (token) return token;
    } catch {}
  }
  return '';
}

function gitlabConfig() {
  loadLocalConfig();
  const host = process.env.GITLAB_HOST || 'gitlab.yc345.tv';
  const token = process.env.GITLAB_TOKEN || keychainToken() || glabToken(host);
  if (!token) throw new Error('authenticate glab, configure GITLAB_TOKEN, or use macOS Keychain');
  return {
    token,
    api: `${process.env.GITLAB_SCHEME || 'https'}://${
      host
    }/api/v4`,
  };
}

export async function gitlabGetAll(api, token, endpoint, fetchImpl = fetch) {
  const output = [];
  let page = '1';
  for (let requestCount = 0; requestCount < 100; requestCount++) {
    const url = new URL(`${api}${endpoint}`);
    url.searchParams.set('page', page);
    const response = await fetchImpl(url, { headers: { 'PRIVATE-TOKEN': token } });
    const text = await response.text();
    if (!response.ok) throw new Error(`GitLab API ${response.status}: ${text.slice(0, 500)}`);
    const batch = JSON.parse(text);
    if (!Array.isArray(batch)) throw new Error('GitLab pagination expected an array');
    output.push(...batch);
    const nextPage = response.headers.get('x-next-page') || '';
    if (!nextPage) return output;
    page = nextPage;
  }
  throw new Error('GitLab pagination exceeded 100 pages');
}

async function queryMrs(project, searchTerms, target = '') {
  const { api, token } = gitlabConfig();
  const byIid = new Map();
  for (const search of [...new Set(searchTerms.filter(Boolean).map(String))]) {
    const params = new URLSearchParams({
      scope: 'all',
      state: 'all',
      per_page: '100',
      search,
    });
    if (target) params.set('target_branch', target);
    const mrs = await gitlabGetAll(
      api,
      token,
      `/projects/${encodeURIComponent(project)}/merge_requests?${params}`,
    );
    for (const mr of mrs) byIid.set(mr.iid, mr);
  }
  return [...byIid.values()];
}

function commitInTarget(repo, commit, target) {
  if (!repo || !commit || !target) return false;
  try {
    execFileSync(
      'git',
      ['-C', repo, 'merge-base', '--is-ancestor', commit, `refs/remotes/origin/${target}`],
      { stdio: 'ignore' },
    );
    return true;
  } catch {
    return false;
  }
}

function refreshTarget(repo, target) {
  try {
    execFileSync('git', ['-C', repo, 'fetch', 'origin', target], {
      stdio: ['ignore', 'ignore', 'pipe'],
    });
  } catch (error) {
    throw new Error(
      `failed to refresh origin/${target}: ${String(error.stderr || error.message || error)}`,
    );
  }
}

function allStrings(value, output = []) {
  if (typeof value === 'string') output.push(value);
  else if (Array.isArray(value)) for (const child of value) allStrings(child, output);
  else if (value && typeof value === 'object') {
    for (const child of Object.values(value)) allStrings(child, output);
  }
  return output;
}

export function branchCandidates(context) {
  const issue = context.selected || {};
  const output = new Set();
  if (issue.branch) output.add(String(issue.branch).trim());
  const branchPattern =
    /(?:^|[^A-Za-z0-9._/-])((?:feat|feature|release)\/[A-Za-z0-9._/-]+|dev_[A-Za-z0-9._/-]+|v\d+(?:\.\d+){1,2}_[A-Za-z0-9._/-]+)(?=$|[^A-Za-z0-9._/-])/g;
  for (const text of allStrings(issue.raw || issue)) {
    for (const match of text.matchAll(branchPattern)) output.add(match[1]);
  }
  return [...output].filter(
    (branch) =>
      branch &&
      !branch.includes('..') &&
      !branch.startsWith('/') &&
      !branch.endsWith('/') &&
      !/^(?:fix|hotfix)\//i.test(branch),
  );
}

function remoteBranchExists(repo, branch) {
  try {
    const output = execFileSync(
      'git',
      ['-C', repo, 'ls-remote', '--heads', 'origin', `refs/heads/${branch}`],
      { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] },
    );
    return Boolean(output.trim());
  } catch (error) {
    throw new Error(`failed to verify remote branch ${branch}: ${String(error.stderr || error.message)}`);
  }
}

async function resolveBranch(context, repo, project) {
  const explicit = branchCandidates(context).filter((branch) => remoteBranchExists(repo, branch));
  if (explicit.length === 1) return { branch: explicit[0], detectedBy: 'work-item-field' };
  if (explicit.length > 1) {
    throw new Error(`multiple verified branches in BUG fields: ${explicit.join(', ')}`);
  }
  const issue = context.selected || {};
  const relatedFieldIds = [];
  for (const field of issue.raw?.work_item_fields || []) {
    if (field?.key !== '_field_linked_story') continue;
    const values = Array.isArray(field.value) ? field.value : [field.value];
    for (const value of values) {
      if (value?.id) relatedFieldIds.push(String(value.id));
    }
  }
  const relatedIds = [
    ...(issue.urls || [])
    .map((url) => /\/(?:detail|workItem\/detail)\/(\d+)/i.exec(url)?.[1] || '')
    .filter((id) => id && id !== String(issue.id)),
    ...relatedFieldIds,
    ...String(issue.relatedRequirement || '').matchAll(/\b\d{5,}\b/g),
  ].map((value) => (Array.isArray(value) ? value[0] : value));
  const searchTerms = [...new Set(relatedIds.filter(Boolean))];
  if (searchTerms.length === 0) {
    throw new Error('BUG contains no related requirement ID for verified MR branch lookup');
  }
  const mrs = (await queryMrs(project, searchTerms)).filter((mr) => {
    const haystack = `${mr.title || ''}\n${mr.description || ''}\n${mr.source_branch || ''}`;
    return searchTerms.some((term) => {
      const escaped = String(term).replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const pattern = /^\d+$/.test(String(term))
        ? new RegExp(`(?:^|\\D)${escaped}(?:\\D|$)`)
        : new RegExp(escaped, 'i');
      return pattern.test(haystack);
    });
  });
  const mrBranches = [
    ...new Set(
      mrs
        .filter((mr) => ['opened', 'merged'].includes(mr.state))
        .map((mr) => String(mr.source_branch || ''))
        .filter(
          (branch) =>
            branch &&
            !/^(?:fix|hotfix)\//i.test(branch) &&
            remoteBranchExists(repo, branch),
        ),
    ),
  ];
  if (mrBranches.length === 1) return { branch: mrBranches[0], detectedBy: 'related-merge-request' };
  if (mrBranches.length > 1) {
    throw new Error(`multiple related remote branches: ${mrBranches.join(', ')}`);
  }
  throw new Error('no unique related requirement branch could be verified');
}

function restorePartial(contextFile) {
  const context = JSON.parse(fs.readFileSync(contextFile, 'utf8'));
  const bugId = String(context.selected?.id || '');
  if (!bugId) throw new Error('context has no selected BUG');
  const partialFile = path.join(
    os.homedir(),
    'Library',
    'Application Support',
    'YCMathHarmony',
    'iteration-bug-attempts',
    `${bugId}.partial.json`,
  );
  if (!fs.existsSync(partialFile)) return { restored: false };
  const partial = JSON.parse(fs.readFileSync(partialFile, 'utf8'));
  if (
    String(partial.selected?.id || '') !== bugId ||
    String(partial.source?.projectKey || '') !== String(context.source?.projectKey || '')
  ) {
    throw new Error('partial delivery record does not match the current BUG');
  }
  for (const repo of partial.repositories || []) {
    if (!repo.worktree || !fs.existsSync(repo.worktree)) {
      throw new Error(`partial delivery worktree is missing: ${repo.worktree || repo.type}`);
    }
    const result = (partial.delivery?.mrResults || []).find((item) => item.type === repo.type);
    if (result?.commit) {
      const head = execFileSync('git', ['-C', repo.worktree, 'rev-parse', 'HEAD'], {
        encoding: 'utf8',
      }).trim();
      if (head !== result.commit) {
        throw new Error(`partial ${repo.type} worktree HEAD does not match recorded commit`);
      }
    }
  }
  context.repositories = partial.repositories || [];
  context.harVersion = partial.harVersion;
  context.verification = partial.verification;
  context.delivery = partial.delivery;
  context.partialRestoredAt = new Date().toISOString();
  fs.writeFileSync(contextFile, `${JSON.stringify(context, null, 2)}\n`, { mode: 0o600 });
  return { restored: true, partialFile, deliveryStatus: context.delivery?.status || '' };
}

function parseArgs(argv) {
  const args = {
    command: argv[0] || '',
    project: '',
    projectKey: '',
    bugId: '',
    target: '',
    repo: '',
    context: '',
  };
  for (let index = 1; index < argv.length; index++) {
    const key = argv[index];
    const value = argv[++index] || '';
    if (key === '--project') args.project = value;
    else if (key === '--project-key') args.projectKey = value;
    else if (key === '--bug-id') args.bugId = value;
    else if (key === '--target') args.target = value;
    else if (key === '--repo') args.repo = value;
    else if (key === '--context') args.context = value;
    else throw new Error(`unknown argument: ${key}`);
  }
  return args;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.command === 'metadata') {
    console.log(metadataComment(args.projectKey, args.bugId, args.target));
    return;
  }
  if (args.command === 'check') {
    if (!args.project || !args.bugId) throw new Error('check requires --project and --bug-id');
    const mrs = await queryMrs(args.project, [args.bugId], args.target);
    const state = classifyBugState(mrs, args);
    if (state.status === 'merged' && args.repo && args.target) {
      refreshTarget(args.repo, args.target);
      state.commitInTarget = commitInTarget(args.repo, state.mergeCommit, args.target);
      if (!state.commitInTarget) {
        state.skip = false;
        state.status = 'merged_not_in_target';
      }
    }
    console.log(JSON.stringify(state));
    return;
  }
  if (args.command === 'resolve-branch') {
    if (!args.context || !args.repo || !args.project) {
      throw new Error('resolve-branch requires --context, --repo and --project');
    }
    const context = JSON.parse(fs.readFileSync(args.context, 'utf8'));
    console.log(JSON.stringify(await resolveBranch(context, args.repo, args.project)));
    return;
  }
  if (args.command === 'restore-partial') {
    if (!args.context) throw new Error('restore-partial requires --context');
    console.log(JSON.stringify(restorePartial(args.context)));
    return;
  }
  throw new Error(
    'Usage: gitlab_bug_state.mjs metadata|check|resolve-branch|restore-partial [options]',
  );
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((error) => {
    console.error(`ERROR: ${error.message}`);
    process.exit(2);
  });
}
