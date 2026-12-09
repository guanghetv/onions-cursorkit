#!/usr/bin/env node

import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

function git(repo, args, options = {}) {
  return execFileSync('git', ['-C', repo, ...args], {
    encoding: 'utf8',
    stdio: ['ignore', 'pipe', options.quiet ? 'ignore' : 'pipe'],
  }).trim();
}

function gitRefExists(repo, ref) {
  try {
    git(repo, ['show-ref', '--verify', '--quiet', ref], { quiet: true });
    return true;
  } catch {
    return false;
  }
}

export function cleanupCrashWorktrees(context) {
  const app = (context.repositories || []).find((repo) => repo.type === 'app');
  const entries = [];
  if (context.onlineSourceRoot && app?.repoRoot) {
    entries.push({
      kind: 'online-source',
      repoRoot: app.repoRoot,
      worktree: context.onlineSourceRoot,
      branch: '',
      targetBranch: '',
    });
  }
  for (const repo of context.repositories || []) {
    if (!repo.repoRoot || !repo.worktree) continue;
    entries.push({
      kind: repo.type || repo.key || 'repository',
      repoRoot: repo.repoRoot,
      worktree: repo.worktree,
      branch: repo.branch || '',
      targetBranch: repo.targetBranch || '',
    });
  }

  const results = [];
  const seen = new Set();
  for (const entry of entries) {
    const key = path.resolve(entry.worktree);
    if (seen.has(key)) continue;
    seen.add(key);
    if (!fs.existsSync(entry.worktree)) {
      results.push({ kind: entry.kind, worktree: entry.worktree, status: 'absent' });
      continue;
    }
    if (path.resolve(entry.repoRoot) === key) {
      results.push({ kind: entry.kind, worktree: entry.worktree, status: 'refused-repository-root' });
      continue;
    }

    let dirty;
    try {
      dirty = git(entry.worktree, ['status', '--porcelain=v1', '--untracked-files=all']);
    } catch (error) {
      results.push({
        kind: entry.kind,
        worktree: entry.worktree,
        status: 'inspect-failed',
        reason: String(error.message || error),
      });
      continue;
    }
    if (dirty) {
      results.push({ kind: entry.kind, worktree: entry.worktree, status: 'dirty-preserved' });
      continue;
    }

    try {
      git(entry.repoRoot, ['worktree', 'remove', entry.worktree]);
    } catch (error) {
      results.push({
        kind: entry.kind,
        worktree: entry.worktree,
        status: 'remove-failed',
        reason: String(error.message || error),
      });
      continue;
    }

    let branchStatus = 'not-applicable';
    if (entry.branch && gitRefExists(entry.repoRoot, `refs/heads/${entry.branch}`)) {
      try {
        const branchHead = git(entry.repoRoot, ['rev-parse', `refs/heads/${entry.branch}`]);
        const remoteBranchExists = gitRefExists(entry.repoRoot, `refs/remotes/origin/${entry.branch}`);
        const targetRef = entry.targetBranch
          ? `refs/remotes/origin/${entry.targetBranch}`
          : '';
        const equalsTarget = Boolean(
          targetRef
          && gitRefExists(entry.repoRoot, targetRef)
          && branchHead === git(entry.repoRoot, ['rev-parse', targetRef]),
        );
        if (remoteBranchExists || equalsTarget) {
          git(entry.repoRoot, ['branch', '-D', entry.branch]);
          branchStatus = 'deleted';
        } else {
          branchStatus = 'preserved-unpushed-commits';
        }
      } catch (error) {
        branchStatus = `delete-failed: ${String(error.message || error)}`;
      }
    }
    results.push({
      kind: entry.kind,
      worktree: entry.worktree,
      status: 'removed',
      branchStatus,
    });
  }
  return results;
}

function main() {
  const contextIndex = process.argv.indexOf('--context');
  const contextFile = contextIndex >= 0 ? process.argv[contextIndex + 1] : '';
  if (!contextFile || !fs.existsSync(contextFile)) {
    throw new Error('Usage: cleanup_crash_worktrees.mjs --context <context.json>');
  }
  const context = JSON.parse(fs.readFileSync(contextFile, 'utf8'));
  console.log(JSON.stringify({ results: cleanupCrashWorktrees(context) }, null, 2));
}

if (process.argv[1] && fs.realpathSync(path.resolve(process.argv[1])) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  try {
    main();
  } catch (error) {
    console.error(`ERROR: ${error.message}`);
    process.exit(2);
  }
}
