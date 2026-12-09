#!/usr/bin/env node

import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';

export function issueHash(issue) {
  const source = [issue?.id || issue?.title, issue?.version]
    .filter(Boolean)
    .join('|');
  return crypto.createHash('sha256').update(source).digest('hex').slice(0, 10);
}

export function legacyIssueHash(issue) {
  const source = [issue?.id, issue?.title, issue?.version, issue?.stack]
    .filter(Boolean)
    .join('|');
  return crypto.createHash('sha256').update(source).digest('hex').slice(0, 10);
}

export function skipKey(issue) {
  const source = [issue?.id || issue?.title, issue?.version]
    .filter(Boolean)
    .join('|');
  return crypto.createHash('sha256').update(source).digest('hex').slice(0, 10);
}

export function completedMarkerPaths(processedDir, hash) {
  return [
    path.join(processedDir, `${hash}.mr-url`),
    path.join(processedDir, `${hash}.json`),
  ];
}

export function findCompletedMarker(processedDir, issue) {
  if (!processedDir || !issue?.stack) return '';
  const hashes = [...new Set([issueHash(issue), legacyIssueHash(issue)])];
  return hashes
    .flatMap((hash) => completedMarkerPaths(processedDir, hash))
    .find((file) => fs.existsSync(file)) || '';
}

export function loadSkippedMarker(skippedDir, issue) {
  if (!skippedDir) return null;
  const marker = path.join(skippedDir, `${skipKey(issue)}.json`);
  if (!fs.existsSync(marker)) return null;
  try {
    const record = JSON.parse(fs.readFileSync(marker, 'utf8'));
    const sameIssue = !record.issueId || !issue?.id || String(record.issueId) === String(issue.id);
    const sameVersion = String(record.observedVersion || '') === String(issue?.version || '');
    if (record.status !== 'skipped' || !sameIssue || !sameVersion) return null;
    return { path: marker, record };
  } catch {
    return null;
  }
}

export function writeSkippedMarker(skippedDir, issue, skipType, reason) {
  if (!skippedDir || !issue?.version) {
    throw new Error('skippedDir and issue version are required');
  }
  fs.mkdirSync(skippedDir, { recursive: true });
  const marker = path.join(skippedDir, `${skipKey(issue)}.json`);
  fs.writeFileSync(marker, JSON.stringify({
    status: 'skipped',
    skipType,
    issueId: issue.id || '',
    issueTitle: issue.title || '',
    observedVersion: issue.version,
    reason: reason || '',
    notifiedAt: new Date().toISOString(),
  }, null, 2));
  return marker;
}

export function selectFirstUnprocessedIssue(report, processedDir, skippedDir = '') {
  const issues = Array.isArray(report?.issues) ? report.issues : [];
  const skipped = [];

  for (let index = 0; index < issues.length; index++) {
    const issue = issues[index];
    if (issue?.processed === true) {
      skipped.push({
        rank: index + 1,
        hash: issue.issueHash || '',
        title: issue.title || issue.id || '未知崩溃',
        completedMarker: issue.sharedDelivery?.mrUrl || '',
        reason: issue.processedReason || issue.sharedDelivery?.status || 'completed_marker',
      });
      continue;
    }
    const skippedMarker = loadSkippedMarker(skippedDir, issue);
    if (skippedMarker) {
      skipped.push({
        rank: index + 1,
        hash: issue.issueHash || '',
        title: issue.title || issue.id || '未知崩溃',
        skipMarker: skippedMarker.path,
        reason: skippedMarker.record.skipType || 'skipped',
        detailReason: skippedMarker.record.reason || '',
      });
      continue;
    }
    if (!issue?.stack) {
      return {
        status: 'missing_stack',
        rank: index + 1,
        skipped,
      };
    }

    const hash = issueHash(issue);
    const completedMarker = findCompletedMarker(processedDir, issue);
    if (completedMarker && !issue.sharedDelivery) {
      skipped.push({
        rank: index + 1,
        hash,
        title: issue.title || issue.id || '未知崩溃',
        completedMarker,
      });
      continue;
    }

    return {
      status: 'selected',
      rank: index + 1,
      hash,
      issue,
      skipped,
    };
  }

  return {
    status: issues.length ? 'all_processed' : 'no_issues',
    skipped,
  };
}

function parseArgs(argv) {
  const args = { report: '', processedDir: '', skippedDir: '' };
  for (let index = 2; index < argv.length; index++) {
    const arg = argv[index];
    if (arg === '--report') args.report = argv[++index] || '';
    else if (arg === '--processed-dir') args.processedDir = argv[++index] || '';
    else if (arg === '--skipped-dir') args.skippedDir = argv[++index] || '';
    else if (arg === '-h' || arg === '--help') args.help = true;
    else throw new Error(`unknown argument: ${arg}`);
  }
  return args;
}

function main() {
  const args = parseArgs(process.argv);
  if (args.help) {
    console.log('Usage: select_unprocessed_issue.mjs --report <report.json> --processed-dir <dir> [--skipped-dir <dir>]');
    return;
  }
  if (!args.report || !args.processedDir) {
    throw new Error('--report and --processed-dir are required');
  }
  const report = JSON.parse(fs.readFileSync(args.report, 'utf8'));
  const selection = selectFirstUnprocessedIssue(report, args.processedDir, args.skippedDir);
  if (selection.status === 'selected') {
    selection.issue = {
      id: selection.issue.id,
      title: selection.issue.title,
      version: selection.issue.version,
      crashCount: selection.issue.crashCount,
      agcDetailUrl: selection.issue.agcDetailUrl,
    };
  }
  console.log(JSON.stringify(selection));
}

if (process.argv[1] && fs.realpathSync(path.resolve(process.argv[1])) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  try {
    main();
  } catch (error) {
    console.error(`ERROR: ${error.message}`);
    process.exit(2);
  }
}
