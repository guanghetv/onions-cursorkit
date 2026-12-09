#!/usr/bin/env node

import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';

const SCRIPT_DIR = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_REGISTRY = path.join(SCRIPT_DIR, '..', 'har-repositories.json');

function usage() {
  console.log(`Usage:
  har_registry.mjs validate [--file <registry>]
  har_registry.mjs get --key <repo-key> [--file <registry>]
  har_registry.mjs resolve (--package <package-name> | --text <stack-text> | --text-file <path>) [--file <registry>]
`);
}

function isRelativeSafePath(value) {
  return (
    typeof value === 'string' &&
    value.length > 0 &&
    !path.isAbsolute(value) &&
    !value.split(/[\\/]+/).includes('..')
  );
}

function isSiblingRepoPath(value) {
  return typeof value === 'string' && /^\.\.\/[^/\\]+$/.test(value);
}

export function validateRegistry(registry) {
  const errors = [];
  if (!registry || typeof registry !== 'object' || Array.isArray(registry)) {
    return ['registry must be an object'];
  }
  if (registry.schemaVersion !== 1) {
    errors.push('schemaVersion must be 1');
  }
  if (!Array.isArray(registry.repositories)) {
    errors.push('repositories must be an array');
    return errors;
  }

  const keys = new Set();
  const packages = new Set();
  for (let index = 0; index < registry.repositories.length; index++) {
    const repo = registry.repositories[index];
    const prefix = `repositories[${index}]`;
    if (!repo || typeof repo !== 'object' || Array.isArray(repo)) {
      errors.push(`${prefix} must be an object`);
      continue;
    }

    for (const field of [
      'key',
      'gitUrl',
      'projectPath',
      'targetBranch',
      'modulePath',
      'packageFile',
      'readmeFile',
      'changelogFile',
      'buildCommand',
      'artifactPath',
    ]) {
      if (typeof repo[field] !== 'string' || repo[field].trim().length === 0) {
        errors.push(`${prefix}.${field} must be a non-empty string`);
      }
    }

    if (typeof repo.key === 'string') {
      if (!/^[a-z0-9][a-z0-9-]*$/.test(repo.key)) {
        errors.push(`${prefix}.key must contain lowercase letters, numbers, or hyphens`);
      }
      if (keys.has(repo.key)) errors.push(`${prefix}.key is duplicated: ${repo.key}`);
      keys.add(repo.key);
    }

    if (!Array.isArray(repo.packages) || repo.packages.length === 0) {
      errors.push(`${prefix}.packages must be a non-empty array`);
    } else {
      for (const packageName of repo.packages) {
        if (typeof packageName !== 'string' || packageName.trim().length === 0) {
          errors.push(`${prefix}.packages contains an invalid package name`);
          continue;
        }
        if (!packageName.startsWith('@yangcong/')) {
          errors.push(`${prefix}.packages may only contain internally maintained @yangcong packages: ${packageName}`);
        }
        if (packages.has(packageName)) {
          errors.push(`${prefix}.packages contains a package mapped by another repository: ${packageName}`);
        }
        packages.add(packageName);
      }
    }

    if (repo.stackPatterns !== undefined) {
      if (
        !Array.isArray(repo.stackPatterns) ||
        repo.stackPatterns.some((item) => typeof item !== 'string' || item.length === 0)
      ) {
        errors.push(`${prefix}.stackPatterns must be an array of non-empty strings`);
      }
    }
    if (
      repo.localRepoPath !== undefined &&
      !isSiblingRepoPath(repo.localRepoPath)
    ) {
      errors.push(`${prefix}.localRepoPath must point to a sibling directory, for example ../NetWork`);
    }
    for (const field of ['modulePath', 'packageFile', 'readmeFile', 'changelogFile', 'artifactPath']) {
      if (repo[field] !== undefined && !isRelativeSafePath(repo[field])) {
        errors.push(`${prefix}.${field} must be a safe relative path`);
      }
    }
  }
  return errors;
}

export function loadRegistry(file = DEFAULT_REGISTRY) {
  const registry = JSON.parse(fs.readFileSync(file, 'utf8'));
  const errors = validateRegistry(registry);
  if (errors.length > 0) {
    throw new Error(`invalid HAR registry:\n- ${errors.join('\n- ')}`);
  }
  return registry;
}

export function resolveRepositories(registry, { packageName = '', text = '' } = {}) {
  const normalized = `${packageName}\n${text}`.toLowerCase();
  return registry.repositories.filter((repo) => {
    if (packageName && repo.packages.includes(packageName)) return true;
    return [...repo.packages, ...(repo.stackPatterns ?? [])].some((pattern) =>
      normalized.includes(String(pattern).toLowerCase()),
    );
  });
}

function parseArgs(argv) {
  const args = { command: argv[0] ?? '', file: DEFAULT_REGISTRY, key: '', packageName: '', text: '' };
  for (let index = 1; index < argv.length; index++) {
    const value = argv[index];
    if (value === '--file') args.file = argv[++index] ?? '';
    else if (value === '--key') args.key = argv[++index] ?? '';
    else if (value === '--package') args.packageName = argv[++index] ?? '';
    else if (value === '--text') args.text = argv[++index] ?? '';
    else if (value === '--text-file') args.text = fs.readFileSync(argv[++index] ?? '', 'utf8');
    else if (value === '-h' || value === '--help') args.command = 'help';
    else throw new Error(`unknown argument: ${value}`);
  }
  return args;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.command === 'help' || !args.command) {
    usage();
    return;
  }
  const registry = loadRegistry(args.file);
  if (args.command === 'validate') {
    console.log(JSON.stringify({ ok: true, file: path.resolve(args.file), count: registry.repositories.length }));
    return;
  }
  if (args.command === 'get') {
    const repo = registry.repositories.find((item) => item.key === args.key);
    if (!repo) {
      console.error(`ERROR: HAR repository is not mapped: ${args.key}`);
      process.exit(3);
    }
    console.log(JSON.stringify(repo));
    return;
  }
  if (args.command === 'resolve') {
    const matches = resolveRepositories(registry, args);
    console.log(JSON.stringify({ count: matches.length, repositories: matches }));
    process.exitCode = matches.length > 0 ? 0 : 3;
    return;
  }
  throw new Error(`unknown command: ${args.command}`);
}

if (process.argv[1] && fs.realpathSync(path.resolve(process.argv[1])) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  try {
    main();
  } catch (error) {
    console.error(`ERROR: ${error.message}`);
    process.exit(2);
  }
}
