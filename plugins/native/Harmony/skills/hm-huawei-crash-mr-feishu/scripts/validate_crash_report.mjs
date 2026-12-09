#!/usr/bin/env node

import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';

const ACCEPTED_STACK_SOURCES = new Set(['live-network-response', 'live-page-dom']);

export function validateCrashReport(report, options) {
  const errors = [];
  const source = report?.source || {};
  if (!source.runId) errors.push('source.runId is missing');
  if (source.captureMode !== 'live-playwright') {
    errors.push('source.captureMode must be live-playwright');
  }
  if (source.browserCacheDisabled !== true) {
    errors.push('source.browserCacheDisabled must be true');
  }
  if (String(source.requestedVersion || '') !== String(options.version || '')) {
    errors.push('source.requestedVersion does not match the requested version');
  }
  if (Number(source.days) !== 7) errors.push('source.days must be 7');
  if (Number(source.top) !== 5) errors.push('source.top must be 5');

  const fetchedAt = Date.parse(source.fetchedAt || '');
  const runStartedAt = Date.parse(source.runStartedAt || '');
  const minimum = Number(options.minimumEpoch || 0) * 1000;
  const maximum = Date.now() + 5 * 60 * 1000;
  if (!Number.isFinite(fetchedAt) || fetchedAt < minimum || fetchedAt > maximum) {
    errors.push('source.fetchedAt is outside the current task');
  }
  if (!Number.isFinite(runStartedAt) || runStartedAt < minimum || runStartedAt > maximum) {
    errors.push('source.runStartedAt is outside the current task');
  }
  if (Number.isFinite(fetchedAt) && Number.isFinite(runStartedAt) && fetchedAt < runStartedAt) {
    errors.push('source.fetchedAt is earlier than source.runStartedAt');
  }

  for (const [index, issue] of (report?.issues || []).entries()) {
    if (issue.stack && !ACCEPTED_STACK_SOURCES.has(issue.stackSource)) {
      errors.push(`issues[${index}].stackSource is invalid`);
    }
  }
  return errors;
}

function parseArgs(argv) {
  const args = { report: '', version: '', minimumEpoch: 0 };
  for (let index = 2; index < argv.length; index++) {
    const value = argv[index];
    if (value === '--report') args.report = argv[++index] || '';
    else if (value === '--version') args.version = argv[++index] || '';
    else if (value === '--minimum-epoch') args.minimumEpoch = Number(argv[++index] || 0);
    else throw new Error(`unknown argument: ${value}`);
  }
  return args;
}

function main() {
  const args = parseArgs(process.argv);
  if (!args.report || !args.version || !Number.isFinite(args.minimumEpoch) || args.minimumEpoch <= 0) {
    throw new Error('Usage: validate_crash_report.mjs --report <file> --version <version> --minimum-epoch <seconds>');
  }
  const report = JSON.parse(fs.readFileSync(args.report, 'utf8'));
  const errors = validateCrashReport(report, args);
  if (errors.length) {
    for (const error of errors) console.error(`ERROR: ${error}`);
    process.exit(3);
  }
  console.log('CRASH_REPORT_VALID=true');
}

if (process.argv[1] && fs.realpathSync(path.resolve(process.argv[1])) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  try {
    main();
  } catch (error) {
    console.error(`ERROR: ${error.message}`);
    process.exit(2);
  }
}
