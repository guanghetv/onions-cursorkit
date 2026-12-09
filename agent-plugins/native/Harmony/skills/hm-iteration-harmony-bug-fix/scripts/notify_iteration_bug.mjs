#!/usr/bin/env node

import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { fileURLToPath } from 'node:url';
import { loadLocalConfig } from './local_config.mjs';

const TITLES = {
  'field-mismatch': '【鸿蒙迭代 BUG 字段不一致】',
  started: '【鸿蒙迭代 BUG 开始修复】',
  'branch-missing': '【鸿蒙迭代 BUG 修复中断：关联分支缺失】',
  'already-fixed': '【鸿蒙迭代 BUG 无需重复修复】',
  interrupted: '【鸿蒙迭代 BUG 修复中断】',
  'partial-failure': '【鸿蒙迭代 BUG 部分交付失败】',
  completed: '【鸿蒙迭代 BUG 修复完成】',
};

function safeText(value) {
  return String(value || '')
    .replace(/https?:\/\/[^\s<>"')\]]+/g, '[链接已隐藏]')
    .replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '')
    .trim();
}

export function markdownLink(label, url) {
  if (!/^https?:\/\//.test(String(url || ''))) return '';
  const safeLabel = safeText(label).replace(/[[\]]/g, '');
  const safeUrl = String(url).replace(/[()\s]/g, (value) => encodeURIComponent(value));
  return `[${safeLabel}](${safeUrl})`;
}

function selectedIssue(context) {
  return context.selected || context.issue || {};
}

function repositoryLinks(context) {
  const links = [];
  for (const result of context.delivery?.mrResults || []) {
    const label = result.type === 'har' ? '查看 HAR MR' : '查看主工程 MR';
    const link = markdownLink(label, result.mrUrl);
    if (link) links.push(link);
  }
  return links;
}

export function buildCardContent(type, context, options = {}) {
  const title = TITLES[type];
  if (!title) throw new Error(`unknown notification type: ${type}`);
  const issue = selectedIssue(context);
  const lines = [title];
  if (issue.title) lines.push(`BUG：${safeText(issue.title)}`);
  if (issue.id) lines.push(`ID：${safeText(issue.id)}`);
  if (issue.status) lines.push(`状态：${safeText(issue.status)}`);
  if (issue.iteration) lines.push(`迭代：${safeText(issue.iteration)}`);
  if (type === 'field-mismatch') {
    const mismatches = context.mismatches || [];
    for (const item of mismatches) {
      lines.push(
        `- ${safeText(item.title || item.id)}：标题${
          item.classification?.titleHarmony ? '符合' : '不符合'
        }，端分类${item.classification?.platformHarmony ? '符合' : '不符合'}（${safeText(
          item.platform || '未填写',
        )}）`,
      );
      const link = markdownLink('查看字段不一致 BUG', item.bugUrl);
      if (link) lines.push(link);
    }
  } else {
    if (options.reason) lines.push(`说明：${safeText(options.reason)}`);
    const bugLink = markdownLink('查看 BUG', issue.bugUrl);
    if (bugLink) lines.push(bugLink);
    const requirementUrl =
      options.requirementUrl ||
      issue.urls?.find((url) => url !== issue.bugUrl && /project\.feishu\.cn/.test(url));
    const requirementLink = markdownLink('查看关联需求', requirementUrl);
    if (requirementLink) lines.push(requirementLink);
    lines.push(...repositoryLinks(context));
    const appMr = markdownLink('查看主工程 MR', options.appMr);
    const harMr = markdownLink('查看 HAR MR', options.harMr);
    if (harMr) lines.push(harMr);
    if (appMr) lines.push(appMr);
  }
  return lines.filter(Boolean).join('\n');
}

export function buildPayload(type, context, options = {}) {
  return {
    msg_type: 'interactive',
    card: {
      config: { wide_screen_mode: true },
      elements: [
        {
          tag: 'div',
          text: {
            tag: 'lark_md',
            content: buildCardContent(type, context, options),
          },
        },
      ],
    },
  };
}

async function postWithRetry(webhook, payload, fetchImpl = fetch) {
  let lastError = '';
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      const response = await fetchImpl(webhook, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const text = await response.text();
      let body;
      try {
        body = JSON.parse(text);
      } catch {
        body = {};
      }
      if (response.ok && (body.code === 0 || body.StatusCode === 0)) return body;
      lastError = `HTTP ${response.status}: ${text.slice(0, 300)}`;
    } catch (error) {
      lastError = String(error.message || error);
    }
    if (attempt < 3) await new Promise((resolve) => setTimeout(resolve, attempt * 1000));
  }
  throw new Error(`Feishu webhook failed after 3 attempts: ${lastError}`);
}

function parseArgs(argv) {
  const args = {
    type: '',
    context: '',
    reason: '',
    requirementUrl: '',
    appMr: '',
    harMr: '',
    dryRun: false,
  };
  for (let index = 0; index < argv.length; index++) {
    const key = argv[index];
    if (key === '--dry-run') args.dryRun = true;
    else {
      const value = argv[++index] || '';
      if (key === '--type') args.type = value;
      else if (key === '--context') args.context = value;
      else if (key === '--reason') args.reason = value;
      else if (key === '--requirement-url') args.requirementUrl = value;
      else if (key === '--app-mr') args.appMr = value;
      else if (key === '--har-mr') args.harMr = value;
      else throw new Error(`unknown argument: ${key}`);
    }
  }
  return args;
}

async function main() {
  loadLocalConfig();
  const args = parseArgs(process.argv.slice(2));
  if (!args.type || !args.context || !fs.existsSync(args.context)) {
    throw new Error('Usage: notify_iteration_bug.mjs --type <type> --context <file> [options]');
  }
  const context = JSON.parse(fs.readFileSync(args.context, 'utf8'));
  const payload = buildPayload(args.type, context, args);
  if (args.dryRun) {
    console.log(JSON.stringify(payload, null, 2));
    return;
  }
  const webhook = process.env.FEISHU_ITERATION_BUG_WEBHOOK || '';
  if (!webhook) throw new Error('configure FEISHU_ITERATION_BUG_WEBHOOK');
  await postWithRetry(webhook, payload);
  console.log('NOTIFICATION=sent');
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((error) => {
    console.error(`ERROR: ${error.message}`);
    process.exit(2);
  });
}
