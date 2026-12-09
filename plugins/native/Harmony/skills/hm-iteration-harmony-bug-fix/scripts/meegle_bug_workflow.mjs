#!/usr/bin/env node

import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

export const ALLOWED_STATUSES = new Set(['待修复', '修复中', '重新打开']);
export const HARMONY_PLATFORM = '鸿蒙HarmonyOS';

function scalarText(value) {
  if (value === null || value === undefined) return '';
  if (typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean') {
    return String(value);
  }
  if (Array.isArray(value)) return value.map(scalarText).filter(Boolean).join(',');
  if (typeof value === 'object') {
    for (const key of [
      'label',
      'name',
      'value',
      'option_name',
      'state_name',
      'status_name',
      'field_value',
      'text',
    ]) {
      const text = scalarText(value[key]);
      if (text) return text;
    }
  }
  return '';
}

function findByKeys(value, keys) {
  if (!value || typeof value !== 'object') return '';
  for (const [key, child] of Object.entries(value)) {
    if (keys.includes(key.toLowerCase())) {
      const text = scalarText(child);
      if (text) return text;
    }
  }
  for (const child of Object.values(value)) {
    if (child && typeof child === 'object') {
      const found = findByKeys(child, keys);
      if (found) return found;
    }
  }
  return '';
}

function findLabeledField(value, labelPattern) {
  if (!value || typeof value !== 'object') return '';
  const label = scalarText(
    value.field_name ??
      value.fieldName ??
      (Object.hasOwn(value, 'key') && Object.hasOwn(value, 'value')
        ? value.name
        : undefined) ??
      value.label ??
      value.display_name ??
      value.displayName ??
      '',
  );
  if (label && labelPattern.test(label)) {
    for (const key of ['field_value', 'fieldValue', 'value', 'values', 'option', 'options']) {
      const text = scalarText(value[key]);
      if (text) return text;
    }
  }
  for (const child of Object.values(value)) {
    if (child && typeof child === 'object') {
      const found = findLabeledField(child, labelPattern);
      if (found) return found;
    }
  }
  return '';
}

function looksLikeWorkItem(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return false;
  if (
    value.work_item_attribute?.work_item_id &&
    value.work_item_attribute?.work_item_name
  ) {
    return true;
  }
  const keys = new Set(Object.keys(value).map((key) => key.toLowerCase()));
  return (
    (keys.has('work_item_id') || keys.has('workitemid')) &&
    (keys.has('name') || keys.has('title') || keys.has('fields'))
  );
}

export function extractWorkItems(payload) {
  const output = [];
  const seen = new Set();
  const visit = (value) => {
    if (!value || typeof value !== 'object') return;
    if (looksLikeWorkItem(value)) {
      const id = findByKeys(value, ['work_item_id', 'workitemid']);
      if (id && !seen.has(id)) {
        output.push(value);
        seen.add(id);
      }
      return;
    }
    if (Array.isArray(value)) {
      for (const child of value) visit(child);
    } else {
      for (const child of Object.values(value)) visit(child);
    }
  };
  visit(payload);
  return output;
}

function collectUrls(value, output = []) {
  if (typeof value === 'string') {
    for (const match of value.matchAll(/https?:\/\/[^\s<>"')\]]+/g)) output.push(match[0]);
  } else if (Array.isArray(value)) {
    for (const child of value) collectUrls(child, output);
  } else if (value && typeof value === 'object') {
    for (const child of Object.values(value)) collectUrls(child, output);
  }
  return output;
}

export function normalizeWorkItem(raw, context = {}) {
  const id = findByKeys(raw, ['work_item_id', 'workitemid', 'id']);
  const title =
    findByKeys(raw, ['name', 'title', 'work_item_name', 'workitemname']) ||
    findLabeledField(raw, /标题|名称/);
  const status =
    findByKeys(raw, [
      'status_name',
      'statename',
      'state_name',
      'status',
      'work_item_status',
    ]) ||
    findLabeledField(raw, /状态/);
  const platform =
    findLabeledField(raw, /bug端分类|bug.*端|端分类|客户端/) ||
    findByKeys(raw, ['bug_platform', 'platform', 'client_platform', 'terminal']);
  const iteration =
    findLabeledField(raw, /规划迭代|所属迭代|迭代/) ||
    findByKeys(raw, ['iteration', 'sprint']);
  const relatedRequirement =
    findLabeledField(raw, /关联需求|所属需求|需求/) ||
    findByKeys(raw, ['related_requirement', 'requirement']);
  const branch =
    findLabeledField(raw, /开发分支|代码分支|分支/) ||
    findByKeys(raw, ['development_branch', 'source_branch', 'branch']);
  const urls = [...new Set(collectUrls(raw))];
  const bugUrl =
    urls.find((url) => /\/detail\/|\/workitem\//.test(url)) ||
    (context.projectKey && id
      ? `https://project.feishu.cn/${context.projectKey}/workItem/detail/${id}`
      : context.viewUrl || '');
  return {
    id,
    title,
    status,
    platform,
    iteration,
    relatedRequirement,
    branch,
    bugUrl,
    urls,
    raw,
  };
}

export function classifyCandidate(item) {
  const statusAllowed = ALLOWED_STATUSES.has(item.status);
  const titleHarmony = /^\s*【H】/.test(item.title);
  const platformHarmony = item.platform === HARMONY_PLATFORM;
  return {
    statusAllowed,
    titleHarmony,
    platformHarmony,
    mismatch: titleHarmony !== platformHarmony,
    eligible: statusAllowed && titleHarmony && platformHarmony,
  };
}

export function selectCandidate(payload, context = {}) {
  const candidates = extractWorkItems(payload).map((raw) => normalizeWorkItem(raw, context));
  const mismatches = [];
  let selected = null;
  for (const item of candidates) {
    const classification = classifyCandidate(item);
    item.classification = classification;
    if (!classification.statusAllowed) continue;
    if (classification.mismatch) {
      mismatches.push(item);
      continue;
    }
    if (!selected && classification.eligible) selected = item;
  }
  return { candidates, mismatches, selected };
}

function meegle(args, options = {}) {
  try {
    return execFileSync('meegle', [...args, '--format', 'json'], {
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
      ...options,
    });
  } catch (error) {
    const stderr = String(error.stderr || error.message || error).trim();
    throw new Error(`meegle ${args.slice(0, 2).join(' ')} failed: ${stderr}`);
  }
}

function requireMeegle() {
  let available = false;
  for (const args of [['version'], ['--version']]) {
    try {
      execFileSync('meegle', args, { stdio: 'ignore' });
      available = true;
      break;
    } catch {}
  }
  if (!available) {
    throw new Error('meegle CLI not found; install with: npm install -g @lark-project/meegle');
  }
  try {
    execFileSync('meegle', ['auth', 'status'], { stdio: 'ignore' });
  } catch {
    throw new Error('meegle is not authenticated; run: meegle auth login --device-code');
  }
}

function parseJsonOutput(text, command) {
  try {
    return JSON.parse(text);
  } catch {
    throw new Error(`${command} did not return valid JSON`);
  }
}

function decodedValue(decoded, keys) {
  for (const key of keys) {
    const value = findByKeys(decoded, [key.toLowerCase()]);
    if (value) return value;
  }
  return '';
}

function fetchView(url) {
  requireMeegle();
  const decoded = parseJsonOutput(
    meegle(['url', 'decode', '--url', url]),
    'meegle url decode',
  );
  const viewId = decodedValue(decoded, ['view_id', 'viewId']);
  const projectKey = decodedValue(decoded, [
    'project_key',
    'projectKey',
    'simple_name',
    'simpleName',
  ]);
  if (!viewId) throw new Error('meegle url decode returned no view_id');
  const allPages = [];
  let previousSignature = '';
  for (let page = 1; page <= 100; page++) {
    const args = ['view', 'get', '--view-id', viewId, '--page-num', String(page)];
    if (projectKey) args.push('--project-key', projectKey);
    args.push(
      '--fields',
      JSON.stringify([
        'description',
        'bug_classification',
        'planning_sprint',
        '_field_linked_story',
      ]),
    );
    const response = parseJsonOutput(meegle(args), 'meegle view get');
    const items = extractWorkItems(response);
    const signature = items
      .map((item) => findByKeys(item, ['work_item_id', 'workitemid']))
      .filter(Boolean)
      .join(',');
    if (page > 1 && signature && signature === previousSignature) break;
    allPages.push(response);
    if (items.length === 0) break;
    previousSignature = signature;
    const hasMore = findByKeys(response, ['has_more', 'hasmore']);
    if (/^(false|0)$/i.test(hasMore)) break;
    const totalPages = Number(findByKeys(response, ['total_pages', 'totalpages', 'page_count']));
    if (Number.isFinite(totalPages) && totalPages > 0 && page >= totalPages) break;
    if (page === 100) throw new Error('meegle view pagination exceeded 100 pages');
  }
  return { decoded, viewId, projectKey, allPages };
}

function writeContext(out, viewUrl, fetched) {
  const selected = selectCandidate(fetched.allPages, {
    projectKey: fetched.projectKey,
    viewUrl,
  });
  const context = {
    schemaVersion: 1,
    source: {
      viewUrl,
      viewId: fetched.viewId,
      projectKey: fetched.projectKey,
      fetchedAt: new Date().toISOString(),
      captureMode: 'live-meegle',
    },
    selected: selected.selected,
    mismatches: selected.mismatches,
    candidates: selected.candidates,
    repositories: [],
    delivery: { status: 'prepared', mrResults: [] },
  };
  fs.writeFileSync(out, `${JSON.stringify(context, null, 2)}\n`, { mode: 0o600 });
  return context;
}

function fetchIssue(url, out) {
  requireMeegle();
  const decoded = parseJsonOutput(
    meegle(['url', 'decode', '--url', url]),
    'meegle url decode',
  );
  const issueId = decodedValue(decoded, ['work_item_id', 'workItemId']);
  const projectKey = decodedValue(decoded, [
    'project_key',
    'projectKey',
    'simple_name',
    'simpleName',
  ]);
  if (!issueId || !projectKey) {
    throw new Error('meegle url decode returned no work_item_id or project key');
  }
  const response = parseJsonOutput(
    meegle([
      'workitem',
      'get',
      '--work-item-id',
      issueId,
      '--project-key',
      projectKey,
      '--fields',
      JSON.stringify([
        'description',
        'bug_classification',
        'planning_sprint',
        '_field_linked_story',
      ]),
    ]),
    'meegle workitem get',
  );
  const issue = normalizeWorkItem(response, { projectKey, viewUrl: url });
  issue.bugUrl = url;
  issue.classification = classifyCandidate(issue);
  const context = {
    schemaVersion: 1,
    source: {
      issueUrl: url,
      projectKey,
      fetchedAt: new Date().toISOString(),
      captureMode: 'live-meegle',
    },
    selected: issue.classification.eligible ? issue : null,
    mismatches: issue.classification.mismatch ? [issue] : [],
    candidates: [issue],
    repositories: [],
    delivery: { status: 'prepared', mrResults: [] },
  };
  fs.writeFileSync(out, `${JSON.stringify(context, null, 2)}\n`, { mode: 0o600 });
  return context;
}

export function transitionTarget(payload, desired) {
  const desiredNames = new Set(
    desired === '已修复' ? ['已修复', '已解决'] : [desired],
  );
  const found = [];
  const visit = (value) => {
    if (!value || typeof value !== 'object') return;
    if (Array.isArray(value)) {
      for (const child of value) visit(child);
      return;
    }
    const id = scalarText(value.transition_id ?? value.transitionId ?? value.id);
    const name = scalarText(
      value.target_state_name ??
        value.targetStateName ??
        value.state_name ??
        value.stateName ??
        value.name,
    );
    if (id && desiredNames.has(name)) found.push({ id, name });
    for (const child of Object.values(value)) visit(child);
  };
  visit(payload);
  return found;
}

function transition(contextFile, desired) {
  requireMeegle();
  const context = JSON.parse(fs.readFileSync(contextFile, 'utf8'));
  const issue = context.selected;
  const projectKey = context.source?.projectKey;
  if (!issue?.id || !projectKey) throw new Error('context has no selected BUG or project key');
  const currentResponse = parseJsonOutput(
    meegle([
      'workitem',
      'get',
      '--work-item-id',
      issue.id,
      '--project-key',
      projectKey,
    ]),
    'meegle workitem get',
  );
  const currentItem = extractWorkItems(currentResponse)[0];
  const currentStatus = currentItem
    ? normalizeWorkItem(currentItem, { projectKey }).status
    : findByKeys(currentResponse, ['status_name', 'statename', 'state_name', 'status']);
  if (!currentStatus) throw new Error('cannot determine current BUG status from Meegle');
  const currentMatchesDesired =
    currentStatus === desired ||
    (desired === '已修复' && ['已修复', '已解决'].includes(currentStatus));
  if (currentMatchesDesired) {
    context.selected.status = currentStatus;
    context.statusCheckedAt = new Date().toISOString();
    fs.writeFileSync(contextFile, `${JSON.stringify(context, null, 2)}\n`, { mode: 0o600 });
    return { changed: false, status: currentStatus };
  }
  const userResponse = parseJsonOutput(meegle(['user', 'me']), 'meegle user me');
  const userKey = findByKeys(userResponse, ['user_key', 'userkey']);
  const workItemType =
    scalarText(issue.raw?.work_item_attribute?.work_item_type?.key) || 'issue';
  if (!userKey) throw new Error('meegle user me returned no user_key');
  const response = parseJsonOutput(
    meegle([
      'workflow',
      'list-state-transitions',
      '--work-item-id',
      issue.id,
      '--project-key',
      projectKey,
      '--work-item-type',
      workItemType,
      '--user-key',
      userKey,
    ]),
    'meegle workflow list-state-transitions',
  );
  const targets = transitionTarget(response, desired);
  if (targets.length !== 1) {
    throw new Error(
      `expected one transition to "${desired}", found ${targets.length}; refusing to guess`,
    );
  }
  meegle([
    'workflow',
    'transition-state',
    '--work-item-id',
    issue.id,
    '--project-key',
    projectKey,
    '--transition-id',
    targets[0].id,
  ]);
  context.selected.status = targets[0].name;
  context.statusUpdatedAt = new Date().toISOString();
  fs.writeFileSync(contextFile, `${JSON.stringify(context, null, 2)}\n`, { mode: 0o600 });
  return { changed: true, status: targets[0].name, transitionId: targets[0].id };
}

function parseArgs(argv) {
  const args = { command: argv[0] || '', url: '', out: '', input: '', context: '', to: '' };
  for (let index = 1; index < argv.length; index++) {
    const key = argv[index];
    const value = argv[++index] || '';
    if (key === '--url') args.url = value;
    else if (key === '--out') args.out = value;
    else if (key === '--input') args.input = value;
    else if (key === '--context') args.context = value;
    else if (key === '--to') args.to = value;
    else throw new Error(`unknown argument: ${key}`);
  }
  return args;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (args.command === 'fetch') {
    if (!args.url || !args.out) throw new Error('fetch requires --url and --out');
    const fetched = fetchView(args.url);
    const context = writeContext(args.out, args.url, fetched);
    console.log(
      JSON.stringify({
        contextFile: path.resolve(args.out),
        selected: context.selected,
        mismatchCount: context.mismatches.length,
      }),
    );
    return;
  }
  if (args.command === 'fetch-issue') {
    if (!args.url || !args.out) throw new Error('fetch-issue requires --url and --out');
    const context = fetchIssue(args.url, args.out);
    console.log(
      JSON.stringify({
        contextFile: path.resolve(args.out),
        selected: context.selected,
        mismatchCount: context.mismatches.length,
      }),
    );
    return;
  }
  if (args.command === 'select') {
    if (!args.input) throw new Error('select requires --input');
    const payload = JSON.parse(fs.readFileSync(args.input, 'utf8'));
    console.log(JSON.stringify(selectCandidate(payload), null, 2));
    return;
  }
  if (args.command === 'transition') {
    if (!args.context || !args.to) throw new Error('transition requires --context and --to');
    console.log(JSON.stringify(transition(args.context, args.to)));
    return;
  }
  throw new Error(
    'Usage: meegle_bug_workflow.mjs fetch|fetch-issue|select|transition [options]',
  );
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    main();
  } catch (error) {
    console.error(`ERROR: ${error.message}`);
    process.exit(2);
  }
}
