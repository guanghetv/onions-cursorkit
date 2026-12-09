#!/usr/bin/env node

import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { loadLocalConfig } from './local_config.mjs';

loadLocalConfig();

function usage() {
  console.log(`Usage:
  gitlab_check_module_mrs.mjs --project <group/repo> --module-path <path> [--target <branch>]

Exit codes:
  0  no conflicting open MR
  3  one or more open MRs modify the same module
`);
}

function normalizePath(value) {
  return String(value || '')
    .replaceAll('\\', '/')
    .replace(/^\.\/+|\/+$/g, '');
}

export function pathsOverlap(left, right) {
  const a = normalizePath(left);
  const b = normalizePath(right);
  if (!a || !b || a === '.' || b === '.') return true;
  return a === b || a.startsWith(`${b}/`) || b.startsWith(`${a}/`);
}

export function findConflicts(mrs, modulePaths) {
  return mrs
    .map((mr) => {
      if (mr.overflow) {
        return { ...mr, matchedPaths: modulePaths, reason: 'GitLab changes list is truncated' };
      }
      const changedPaths = (mr.changes || []).flatMap((change) =>
        [change.old_path, change.new_path].filter(Boolean),
      );
      const matchedPaths = changedPaths.filter((changed) =>
        modulePaths.some((modulePath) => pathsOverlap(changed, modulePath)),
      );
      return matchedPaths.length > 0 ? { ...mr, matchedPaths: [...new Set(matchedPaths)] } : null;
    })
    .filter(Boolean);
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
  } catch (_) {
    return '';
  }
}

function parseArgs(argv) {
  const args = { project: '', target: '', modulePaths: [] };
  for (let index = 0; index < argv.length; index++) {
    const value = argv[index];
    if (value === '--project') args.project = argv[++index] ?? '';
    else if (value === '--target') args.target = argv[++index] ?? '';
    else if (value === '--module-path') args.modulePaths.push(argv[++index] ?? '');
    else if (value === '-h' || value === '--help') args.help = true;
    else throw new Error(`unknown argument: ${value}`);
  }
  return args;
}

async function gitlabGet(api, token, endpoint) {
  const response = await fetch(`${api}${endpoint}`, {
    headers: { 'PRIVATE-TOKEN': token },
  });
  const text = await response.text();
  if (!response.ok) {
    throw new Error(`GitLab API ${response.status}: ${text.slice(0, 500)}`);
  }
  return JSON.parse(text);
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.help) {
    usage();
    return;
  }
  args.modulePaths = args.modulePaths.map(normalizePath).filter(Boolean);
  if (!args.project || args.modulePaths.length === 0) {
    usage();
    process.exit(2);
  }

  const token = process.env.GITLAB_TOKEN || keychainToken();
  if (!token) throw new Error('configure GITLAB_TOKEN or macOS Keychain');
  const scheme = process.env.GITLAB_SCHEME || 'https';
  const host = process.env.GITLAB_HOST || 'gitlab.yc345.tv';
  const api = `${scheme}://${host}/api/v4`;
  const project = encodeURIComponent(args.project);
  const params = new URLSearchParams({ state: 'opened', per_page: '100' });
  if (args.target) params.set('target_branch', args.target);

  const openMrs = [];
  for (let page = 1; ; page++) {
    params.set('page', String(page));
    const batch = await gitlabGet(api, token, `/projects/${project}/merge_requests?${params}`);
    openMrs.push(...batch);
    if (batch.length < 100) break;
  }
  const detailed = [];
  for (const mr of openMrs) {
    const changes = await gitlabGet(
      api,
      token,
      `/projects/${project}/merge_requests/${mr.iid}/changes`,
    );
    detailed.push({
      iid: mr.iid,
      title: mr.title,
      webUrl: mr.web_url,
      sourceBranch: mr.source_branch,
      targetBranch: mr.target_branch,
      changes: changes.changes || [],
      overflow: Boolean(changes.overflow),
    });
  }

  const conflicts = findConflicts(detailed, args.modulePaths);
  console.log(
    JSON.stringify({
      blocked: conflicts.length > 0,
      project: args.project,
      modulePaths: args.modulePaths,
      conflicts,
    }),
  );
  process.exitCode = conflicts.length > 0 ? 3 : 0;
}

if (process.argv[1] && fs.realpathSync(path.resolve(process.argv[1])) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  main().catch((error) => {
    console.error(`ERROR: ${error.message}`);
    process.exit(2);
  });
}
