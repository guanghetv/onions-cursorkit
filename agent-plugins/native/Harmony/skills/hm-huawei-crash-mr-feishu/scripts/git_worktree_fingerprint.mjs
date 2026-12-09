#!/usr/bin/env node

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import process from 'node:process';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

function git(repo, args, options = {}) {
  return execFileSync('git', ['-C', repo, ...args], { encoding: 'utf8', ...options });
}

export function fingerprintWorktree(repo) {
  const root = git(repo, ['rev-parse', '--show-toplevel']).trim();
  const head = git(root, ['rev-parse', 'HEAD']).trim();
  const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'agc-git-index-'));
  const indexFile = path.join(tempDir, 'index');
  const env = { ...process.env, GIT_INDEX_FILE: indexFile };
  try {
    git(root, ['read-tree', 'HEAD'], { env });
    git(root, ['add', '-A'], { env });
    const tree = git(root, ['write-tree'], { env }).trim();
    return { head, tree };
  } finally {
    fs.rmSync(tempDir, { recursive: true, force: true });
  }
}

if (process.argv[1] && fs.realpathSync(path.resolve(process.argv[1])) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  const repoIndex = process.argv.indexOf('--repo');
  if (repoIndex < 0 || !process.argv[repoIndex + 1]) {
    console.error('Usage: git_worktree_fingerprint.mjs --repo <worktree>');
    process.exit(2);
  }
  try {
    console.log(JSON.stringify(fingerprintWorktree(process.argv[repoIndex + 1])));
  } catch (error) {
    console.error(`ERROR: ${error.message}`);
    process.exit(2);
  }
}
