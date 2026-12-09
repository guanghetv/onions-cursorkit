#!/usr/bin/env node

import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';
import {
  findAppDependencies,
  parseVersion,
  readPackageVersion,
  replaceDependency,
  replacePackageVersion,
} from '../../hm-huawei-crash-mr-feishu/scripts/har_version.mjs';

export function nextTestVersion(current) {
  const [major, minor, patch] = parseVersion(current);
  return `${major}.${minor}.${patch + 1}`;
}

function loadContext(file) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

function saveContext(file, context) {
  fs.writeFileSync(file, `${JSON.stringify(context, null, 2)}\n`, { mode: 0o600 });
}

function applyVersion(contextFile, packageFile, packageName = '') {
  const context = loadContext(contextFile);
  const har = (context.repositories || []).find((repo) => repo.type === 'har');
  if (!har) throw new Error('context has no HAR repository');
  const packages = har.packages || [];
  const selectedPackage = packageName || (packages.length === 1 ? packages[0] : '');
  if (!selectedPackage || !packages.includes(selectedPackage)) {
    throw new Error(
      `select the actual HAR package with --package; allowed values: ${packages.join(', ')}`,
    );
  }
  const expectedFile = path.resolve(har.worktree, har.packageFile);
  if (path.resolve(packageFile) !== expectedFile) {
    throw new Error(`package file must match registry path: ${expectedFile}`);
  }
  const current = readPackageVersion(packageFile);
  const next = nextTestVersion(current);
  if (parseVersion(next)[2] === 0) throw new Error('test HAR version patch must be non-zero');
  replacePackageVersion(packageFile, next);
  har.selectedPackage = selectedPackage;
  context.harVersion = { current, next, kind: 'test', appliedAt: new Date().toISOString() };
  saveContext(contextFile, context);
  return context.harVersion;
}

function updateAppDependencies(contextFile) {
  const context = loadContext(contextFile);
  const har = (context.repositories || []).find((repo) => repo.type === 'har');
  const app = (context.repositories || []).find((repo) => repo.type === 'app');
  if (!har || !app || !context.harVersion?.next) {
    throw new Error('context requires app, HAR and an applied test version');
  }
  const packageName = har.selectedPackage || '';
  if (!packageName) throw new Error('HAR registry has no package name');
  const dependencies = findAppDependencies(app.worktree, packageName);
  if (dependencies.length === 0) {
    throw new Error(`app declares no dependency for ${packageName}`);
  }
  for (const dependency of dependencies) {
    if (/^(?:file:|https?:|git:)/.test(dependency.version)) {
      throw new Error(`refusing to replace non-registry dependency: ${dependency.file}`);
    }
    replaceDependency(dependency.file, packageName, context.harVersion.next);
  }
  context.harVersion.packageName = packageName;
  context.harVersion.appDependencyFiles = dependencies.map((item) => item.file);
  saveContext(contextFile, context);
  return {
    packageName,
    version: context.harVersion.next,
    files: dependencies.map((item) => item.file),
  };
}

function verifyContext(contextFile) {
  const context = loadContext(contextFile);
  const har = (context.repositories || []).find((repo) => repo.type === 'har');
  const app = (context.repositories || []).find((repo) => repo.type === 'app');
  if (!har || !app || !context.harVersion?.next) throw new Error('incomplete cross-repo context');
  const actual = readPackageVersion(path.join(har.worktree, har.packageFile));
  if (actual !== context.harVersion.next || parseVersion(actual)[2] === 0) {
    throw new Error(`HAR version is not the planned test version: ${actual}`);
  }
  const dependencies = findAppDependencies(app.worktree, context.harVersion.packageName);
  if (
    dependencies.length === 0 ||
    dependencies.some((item) => item.version !== context.harVersion.next)
  ) {
    throw new Error('not all app dependency declarations use the planned test version');
  }
  return { ok: true, version: actual, dependencyCount: dependencies.length };
}

function parseArgs(argv) {
  const args = { command: argv[0] || '', context: '', packageFile: '', packageName: '' };
  for (let index = 1; index < argv.length; index++) {
    const key = argv[index];
    const value = argv[++index] || '';
    if (key === '--context') args.context = value;
    else if (key === '--package-file') args.packageFile = value;
    else if (key === '--package') args.packageName = value;
    else throw new Error(`unknown argument: ${key}`);
  }
  return args;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.context) throw new Error('all commands require --context');
  if (args.command === 'apply') {
    if (!args.packageFile) throw new Error('apply requires --package-file');
    console.log(JSON.stringify(applyVersion(args.context, args.packageFile, args.packageName)));
  } else if (args.command === 'update-app-dependencies') {
    console.log(JSON.stringify(updateAppDependencies(args.context)));
  } else if (args.command === 'verify') {
    console.log(JSON.stringify(verifyContext(args.context)));
  } else {
    throw new Error('Usage: har_test_version.mjs apply|update-app-dependencies|verify');
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    main();
  } catch (error) {
    console.error(`ERROR: ${error.message}`);
    process.exit(2);
  }
}
