#!/usr/bin/env node
/**
 * Formal version bump for perf-scan SDK fixes.
 * x.y.z -> x.(y+1).0 for every @yangcong HAR in the repo, plus intra-repo pins,
 * CHANGELOG, and the README line that declares the current version.
 */

import fs from 'node:fs';
import path from 'node:path';

const SKIP_DIRS = new Set([
  '.git',
  'oh_modules',
  'node_modules',
  'build',
  '.hvigor',
  'demo',
  'ademo',
  'entry',
]);

function usage() {
  console.log(`Usage:
  bump_formal_versions.mjs bump --worktree <dir> --context <json> --key <repo-key>
  bump_formal_versions.mjs apply-app --worktree <dir> --context <json>
`);
}

function parseArgs(argv) {
  const args = { command: argv[0] || '', worktree: '', context: '', key: '' };
  for (let index = 1; index < argv.length; index++) {
    const flag = argv[index];
    const value = argv[++index] || '';
    if (flag === '--worktree') args.worktree = value;
    else if (flag === '--context') args.context = value;
    else if (flag === '--key') args.key = value;
    else if (flag === '-h' || flag === '--help') args.command = 'help';
    else throw new Error(`unknown argument: ${flag}`);
  }
  return args;
}

function parseVersion(value) {
  const match = /^(\d+)\.(\d+)\.(\d+)$/.exec(String(value).trim());
  if (!match) throw new Error(`invalid three-part version: ${value}`);
  return match.slice(1).map(Number);
}

function nextFormalVersion(current) {
  const [major, minor] = parseVersion(current);
  return `${major}.${minor + 1}.0`;
}

function compareVersion(left, right) {
  const a = parseVersion(left);
  const b = parseVersion(right);
  for (let index = 0; index < 3; index++) {
    if (a[index] !== b[index]) return a[index] - b[index];
  }
  return 0;
}

function skipTrivia(content, start) {
  let index = start;
  while (index < content.length) {
    if (/\s/.test(content[index])) index += 1;
    else if (content.startsWith('//', index)) {
      index = content.indexOf('\n', index + 2);
      if (index < 0) return content.length;
    } else if (content.startsWith('/*', index)) {
      const end = content.indexOf('*/', index + 2);
      if (end < 0) throw new Error('unterminated block comment');
      index = end + 2;
    } else break;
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
    } else value += char;
  }
  throw new Error('unterminated string');
}

function locateTopLevelKey(content, keyName) {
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
    if (depth !== 1 || key.value !== keyName) continue;
    const colon = skipTrivia(content, key.end);
    if (content[colon] !== ':') continue;
    const valueStart = skipTrivia(content, colon + 1);
    if (content[valueStart] !== '"' && content[valueStart] !== "'") continue;
    matches.push(readQuoted(content, valueStart));
  }
  return matches;
}

function readPackageField(file, keyName) {
  const content = fs.readFileSync(file, 'utf8');
  const matches = locateTopLevelKey(content, keyName);
  if (matches.length !== 1) return '';
  return matches[0].value;
}

function replacePackageVersion(file, version) {
  parseVersion(version);
  const content = fs.readFileSync(file, 'utf8');
  const matches = locateTopLevelKey(content, 'version');
  if (matches.length !== 1) throw new Error(`expected one top-level version in ${file}`);
  const match = matches[0];
  parseVersion(match.value);
  const updated = `${content.slice(0, match.valueStart)}${version}${content.slice(match.valueEnd)}`;
  fs.writeFileSync(file, updated);
  return match.value;
}

function walkPackageFiles(root) {
  const output = [];
  const visit = (directory) => {
    let entries = [];
    try {
      entries = fs.readdirSync(directory, { withFileTypes: true });
    } catch {
      return;
    }
    for (const entry of entries) {
      if (SKIP_DIRS.has(entry.name)) continue;
      const absolute = path.join(directory, entry.name);
      if (entry.isDirectory()) visit(absolute);
      else if (entry.name === 'oh-package.json5') output.push(absolute);
    }
  };
  visit(root);
  return output;
}

function isSemver(value) {
  return /^\d+\.\d+\.\d+$/.test(String(value).trim());
}

function replaceDependency(file, packageName, value) {
  const escaped = packageName.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const pattern = new RegExp(`(["']${escaped}["']\\s*:\\s*["'])([^"']+)(["'])`, 'g');
  const content = fs.readFileSync(file, 'utf8');
  let replaced = 0;
  const updated = content.replace(pattern, (full, before, oldValue, after) => {
    const current = String(oldValue).trim();
    if (/^(?:file:|https?:|git:)/.test(current) || !isSemver(current)) return full;
    replaced += 1;
    return `${before}${value}${after}`;
  });
  if (replaced > 0) fs.writeFileSync(file, updated);
  return replaced;
}

function updateChangelog(file, version) {
  if (!fs.existsSync(file)) return false;
  const content = fs.readFileSync(file, 'utf8');
  if (new RegExp(`^#{2,3}\\s+${version.replace(/\./g, '\\.')}\\s*$`, 'm').test(content)) return false;
  const heading = content.match(/^(#{2,3})\s+\d+\.\d+\.\d+\s*$/m);
  const level = heading ? heading[1] : '###';
  const block = `${level} ${version}\n- 修复扫描发现的性能/泄漏问题\n\n`;
  let updated;
  if (heading && heading.index !== undefined) {
    updated = `${content.slice(0, heading.index)}${block}${content.slice(heading.index)}`;
  } else {
    updated = `${block}${content}`;
  }
  fs.writeFileSync(file, updated);
  return true;
}

function replaceVersionToken(line, oldVersion, newVersion) {
  const pattern = new RegExp(`(?<![\\d.])${oldVersion.replace(/\./g, '\\.')}(?![\\d.])`);
  if (!pattern.test(line)) return line;
  return line.replace(pattern, newVersion);
}

function updateReadme(file, oldVersion, newVersion) {
  if (!oldVersion || !fs.existsSync(file)) return false;
  const raw = fs.readFileSync(file, 'utf8');
  const newline = raw.includes('\r\n') ? '\r\n' : '\n';
  const lines = raw.split(/\r?\n/);
  let changed = false;
  const decl = /(?:最新版本|当前版本)\s*[:：]\s*(?:tag_)?(\d+\.\d+\.\d+)/;
  for (let index = 0; index < lines.length; index++) {
    const line = lines[index];
    const declared = line.match(decl);
    if (declared && declared[1] === oldVersion) {
      lines[index] = replaceVersionToken(line, oldVersion, newVersion);
      changed = true;
      continue;
    }
    if (index < 30 && /^#\s+\d+\.\d+\.\d+\s*$/.test(line.trim())) {
      const headingVersion = line.trim().slice(1).trim();
      if (headingVersion === oldVersion) {
        lines[index] = replaceVersionToken(line, oldVersion, newVersion);
        changed = true;
      }
    }
    if (index < 30 && line.includes(`RELEASE:${oldVersion}`)) {
      lines[index] = line.replaceAll(`RELEASE:${oldVersion}`, `RELEASE:${newVersion}`);
      changed = true;
    }
  }
  if (!changed) return false;
  fs.writeFileSync(file, lines.join(newline));
  return true;
}

function loadContext(file) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

function saveContext(file, data) {
  fs.writeFileSync(file, `${JSON.stringify(data, null, 2)}\n`);
}

function collectModules(worktree) {
  const modules = [];
  for (const file of walkPackageFiles(worktree)) {
    const name = readPackageField(file, 'name');
    const version = readPackageField(file, 'version');
    if (!name.startsWith('@yangcong/') || !isSemver(version)) continue;
    modules.push({
      name,
      version,
      file,
      dir: path.dirname(file),
    });
  }
  return modules;
}

function bump(worktree, contextFile, repoKey) {
  if (!worktree || !contextFile || !repoKey) {
    throw new Error('bump requires --worktree, --context and --key');
  }
  const modules = collectModules(worktree);
  if (modules.length === 0) {
    console.log(JSON.stringify({ bumped: false, packages: {} }));
    return;
  }
  const highest = modules.map((item) => item.version).sort(compareVersion).at(-1);
  const next = nextFormalVersion(highest);
  const packages = {};
  const notes = [];
  for (const module of modules) {
    const previous = replacePackageVersion(module.file, next);
    packages[module.name] = { from: previous, to: next };
    notes.push(`${module.name}: ${previous} -> ${next}`);
    const changelog = path.join(module.dir, 'CHANGELOG.md');
    updateChangelog(changelog, next);
    updateReadme(path.join(module.dir, 'README.md'), previous, next);
  }
  const names = new Set(modules.map((item) => item.name));
  for (const module of modules) {
    for (const name of names) {
      replaceDependency(module.file, name, next);
    }
  }
  const rootReadme = path.join(worktree, 'README.md');
  for (const module of modules) {
    updateReadme(rootReadme, packages[module.name].from, next);
  }

  const context = loadContext(contextFile);
  context.versionBumps = context.versionBumps || {};
  for (const [name, info] of Object.entries(packages)) {
    context.versionBumps[name] = info.to;
  }
  const repo = (context.repos || []).find((item) => item.key === repoKey);
  if (repo) repo.versionBump = { next, packages };
  saveContext(contextFile, context);
  console.log(JSON.stringify({ bumped: true, next, packages, notes }));
}

function applyApp(worktree, contextFile) {
  if (!worktree || !contextFile) throw new Error('apply-app requires --worktree and --context');
  const context = loadContext(contextFile);
  const bumps = context.versionBumps || {};
  const files = walkPackageFiles(worktree);
  const updated = [];
  for (const [packageName, version] of Object.entries(bumps)) {
    if (!isSemver(version)) continue;
    for (const file of files) {
      const count = replaceDependency(file, packageName, version);
      if (count > 0) updated.push({ file: path.relative(worktree, file), packageName, version, count });
    }
  }
  console.log(JSON.stringify({ updated }));
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.command || args.command === 'help') {
    usage();
    return;
  }
  if (args.command === 'bump') bump(args.worktree, args.context, args.key);
  else if (args.command === 'apply-app') applyApp(args.worktree, args.context);
  else throw new Error(`unknown command: ${args.command}`);
}

try {
  main();
} catch (error) {
  console.error(`ERROR: ${error.message}`);
  process.exit(2);
}
