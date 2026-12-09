#!/usr/bin/env node

import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';

function usage() {
  console.log(`Usage:
  har_version.mjs calculate --current <x.y.z> [--api-change]
  har_version.mjs read --file <oh-package.json5>
  har_version.mjs apply --file <oh-package.json5> [--api-change] [--context <context.json>]
  har_version.mjs find-app-dependencies --root <app-root> --package <package-name>
  har_version.mjs resolve-app-dependency --root <app-root> --package <package-name>
  har_version.mjs replace-dependency --file <oh-package.json5> --package <package-name> --value <version-or-file>
  har_version.mjs update-app-dependencies --root <app-root> --package <package-name> --value <version>
  har_version.mjs verify-docs --worktree <repo> --readme <path> --changelog <path> --version <x.y.0>
`);
}

export function parseVersion(value) {
  const match = /^(\d+)\.(\d+)\.(\d+)$/.exec(String(value).trim());
  if (!match) throw new Error(`invalid three-part HAR version: ${value}`);
  return match.slice(1).map(Number);
}

export function nextFormalVersion(current, apiChange = false) {
  const [major, minor] = parseVersion(current);
  return apiChange ? `${major + 1}.0.0` : `${major}.${minor + 1}.0`;
}

function skipTrivia(content, start) {
  let index = start;
  while (index < content.length) {
    if (/\s/.test(content[index])) {
      index += 1;
    } else if (content.startsWith('//', index)) {
      index = content.indexOf('\n', index + 2);
      if (index < 0) return content.length;
    } else if (content.startsWith('/*', index)) {
      const end = content.indexOf('*/', index + 2);
      if (end < 0) throw new Error('unterminated block comment');
      index = end + 2;
    } else {
      break;
    }
  }
  return index;
}

function readQuoted(content, start) {
  const quote = content[start];
  if (quote !== '"' && quote !== "'") throw new Error('expected quoted string');
  let value = '';
  for (let index = start + 1; index < content.length; index++) {
    const char = content[index];
    if (char === '\\') {
      value += content[index + 1] ?? '';
      index += 1;
    } else if (char === quote) {
      return { value, valueStart: start + 1, valueEnd: index, end: index + 1 };
    } else {
      value += char;
    }
  }
  throw new Error('unterminated string');
}

function locateTopLevelVersion(content) {
  let depth = 0;
  const matches = [];
  for (let index = 0; index < content.length; index++) {
    if (content.startsWith('//', index) || content.startsWith('/*', index)) {
      index = skipTrivia(content, index) - 1;
      continue;
    }
    const char = content[index];
    if (char === '{' || char === '[') {
      depth += 1;
      continue;
    }
    if (char === '}' || char === ']') {
      depth -= 1;
      continue;
    }
    if (char !== '"' && char !== "'") continue;
    const key = readQuoted(content, index);
    index = key.end - 1;
    if (depth !== 1 || key.value !== 'version') continue;
    const colon = skipTrivia(content, key.end);
    if (content[colon] !== ':') continue;
    const valueStart = skipTrivia(content, colon + 1);
    if (content[valueStart] !== '"' && content[valueStart] !== "'") {
      throw new Error('top-level version must be a quoted string');
    }
    matches.push(readQuoted(content, valueStart));
  }
  if (matches.length !== 1) {
    throw new Error(`expected one top-level package version, found ${matches.length}`);
  }
  return matches[0];
}

export function readPackageVersion(file) {
  const content = fs.readFileSync(file, 'utf8');
  const match = locateTopLevelVersion(content);
  parseVersion(match.value);
  return match.value;
}

export function replacePackageVersion(file, version) {
  parseVersion(version);
  const content = fs.readFileSync(file, 'utf8');
  const match = locateTopLevelVersion(content);
  parseVersion(match.value);
  const updated = `${content.slice(0, match.valueStart)}${version}${content.slice(match.valueEnd)}`;
  fs.writeFileSync(file, updated);
}

function walkPackageFiles(root) {
  const ignored = new Set(['.git', '.cursor', 'oh_modules', 'node_modules', 'build', '.hvigor']);
  const output = [];
  const visit = (directory) => {
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
      if (ignored.has(entry.name)) continue;
      const absolute = path.join(directory, entry.name);
      if (entry.isDirectory()) visit(absolute);
      else if (entry.name === 'oh-package.json5') output.push(absolute);
    }
  };
  visit(root);
  return output;
}

export function findAppDependencies(root, packageName) {
  const escaped = packageName.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const pattern = new RegExp(`(["']${escaped}["']\\s*:\\s*["'])([^"']+)(["'])`, 'g');
  const results = [];
  for (const file of walkPackageFiles(root)) {
    const content = fs.readFileSync(file, 'utf8');
    for (const match of content.matchAll(pattern)) {
      results.push({
        file: path.relative(root, file),
        version: match[2].trim(),
        offset: match.index,
      });
    }
  }
  return results;
}

export function resolveAppDependency(root, packageName) {
  const declarations = findAppDependencies(root, packageName);
  if (!declarations.length) {
    throw new Error(`no app dependency declaration found for ${packageName}`);
  }
  const versions = [...new Set(declarations.map((item) => item.version))];
  if (versions.length !== 1) {
    throw new Error(`inconsistent app dependency versions for ${packageName}: ${versions.join(', ')}`);
  }
  return {
    packageName,
    version: versions[0],
    declarations,
  };
}

export function replaceDependency(file, packageName, value) {
  const escaped = packageName.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const pattern = new RegExp(`(["']${escaped}["']\\s*:\\s*["'])([^"']+)(["'])`, 'g');
  const content = fs.readFileSync(file, 'utf8');
  let replaced = 0;
  const updated = content.replace(pattern, (_full, before, _old, after) => {
    replaced += 1;
    return `${before}${value}${after}`;
  });
  if (replaced === 0) throw new Error(`${packageName} was not found in ${file}`);
  fs.writeFileSync(file, updated);
  return replaced;
}

function parseArgs(argv) {
  const args = { command: argv[0] ?? '', apiChange: false };
  for (let index = 1; index < argv.length; index++) {
    const value = argv[index];
    if (value === '--current') args.current = argv[++index] ?? '';
    else if (value === '--file') args.file = argv[++index] ?? '';
    else if (value === '--context') args.context = argv[++index] ?? '';
    else if (value === '--root') args.root = argv[++index] ?? '';
    else if (value === '--package') args.packageName = argv[++index] ?? '';
    else if (value === '--value') args.value = argv[++index] ?? '';
    else if (value === '--worktree') args.worktree = argv[++index] ?? '';
    else if (value === '--readme') args.readme = argv[++index] ?? '';
    else if (value === '--changelog') args.changelog = argv[++index] ?? '';
    else if (value === '--version') args.version = argv[++index] ?? '';
    else if (value === '--api-change') args.apiChange = true;
    else if (value === '-h' || value === '--help') args.command = 'help';
    else throw new Error(`unknown argument: ${value}`);
  }
  return args;
}

function updateContext(file, oldVersion, newVersion, apiChange) {
  if (!file) return;
  const context = JSON.parse(fs.readFileSync(file, 'utf8'));
  context.harVersion = { old: oldVersion, next: newVersion, apiChange };
  fs.writeFileSync(file, JSON.stringify(context, null, 2));
}

function verifyDocs(args) {
  parseVersion(args.version);
  const files = [
    ['README', path.join(args.worktree, args.readme)],
    ['CHANGELOG', path.join(args.worktree, args.changelog)],
  ];
  for (const [label, file] of files) {
    if (!fs.existsSync(file)) throw new Error(`${label} file does not exist: ${file}`);
    if (!fs.readFileSync(file, 'utf8').includes(args.version)) {
      throw new Error(`${label} does not mention new version ${args.version}: ${file}`);
    }
  }
  console.log(JSON.stringify({ ok: true, version: args.version }));
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.command || args.command === 'help') {
    usage();
    return;
  }
  if (args.command === 'calculate') {
    console.log(nextFormalVersion(args.current, args.apiChange));
    return;
  }
  if (args.command === 'read') {
    console.log(readPackageVersion(args.file));
    return;
  }
  if (args.command === 'apply') {
    const oldVersion = readPackageVersion(args.file);
    const newVersion = nextFormalVersion(oldVersion, args.apiChange);
    replacePackageVersion(args.file, newVersion);
    updateContext(args.context, oldVersion, newVersion, args.apiChange);
    console.log(JSON.stringify({ oldVersion, newVersion, apiChange: args.apiChange }));
    return;
  }
  if (args.command === 'find-app-dependencies') {
    console.log(JSON.stringify(findAppDependencies(args.root, args.packageName), null, 2));
    return;
  }
  if (args.command === 'resolve-app-dependency') {
    if (!args.root || !args.packageName) {
      throw new Error('--root and --package are required');
    }
    console.log(JSON.stringify(resolveAppDependency(args.root, args.packageName), null, 2));
    return;
  }
  if (args.command === 'replace-dependency') {
    console.log(
      JSON.stringify({
        replaced: replaceDependency(args.file, args.packageName, args.value),
        file: args.file,
      }),
    );
    return;
  }
  if (args.command === 'update-app-dependencies') {
    const dependencies = findAppDependencies(args.root, args.packageName);
    if (dependencies.length === 0) {
      throw new Error(`no app dependency declaration found for ${args.packageName}`);
    }
    const files = [...new Set(dependencies.map((item) => item.file))];
    for (const file of files) {
      replaceDependency(path.join(args.root, file), args.packageName, args.value);
    }
    console.log(JSON.stringify({ files, packageName: args.packageName, version: args.value }));
    return;
  }
  if (args.command === 'verify-docs') {
    verifyDocs(args);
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
