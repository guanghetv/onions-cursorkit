#!/usr/bin/env node
/**
 * AGC Crash fetcher (best-effort).
 *
 * - Uses Playwright with a persistent user profile to avoid handling passwords.
 * - Reuses a persistent login session stored outside the repository.
 * - Can auto-login from AGC_ACCOUNT/AGC_PASSWORD when the session expires.
 * - Opens a visible browser for MFA/captcha when unattended login fails.
 * - After login, switches to the target team and opens the target app before reading crashes.
 * - Navigates to the crash page and extracts "top N issues in last X days".
 *
 * This script intentionally does NOT store credentials. Do not paste passwords into CLI args.
 */

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import crypto from 'node:crypto';
import process from 'node:process';
import { execFileSync, execSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { queryDeliveryState } from './gitlab_crash_delivery.mjs';
import { loadLocalConfig } from './local_config.mjs';
import {
  findCompletedMarker,
  issueHash,
  loadSkippedMarker,
} from './select_unprocessed_issue.mjs';

loadLocalConfig();
const DEFAULT_AGC_URL =
  'https://developer.huawei.com/consumer/cn/service/josp/agc/index.html#/myProject/388421841222272835/101653523124771010?appId=5765880207854782639';
const AGC_PROJECT_LIST_URL =
  'https://developer.huawei.com/consumer/cn/service/josp/agc/index.html#/myProject';
const DEFAULT_AGC_TEAM_NAME = '光合新知（北京）科技有限公司';
const DEFAULT_AGC_APP_NAME = '洋葱学园鸿蒙版';

function usage() {
  const self = path.basename(process.argv[1] ?? 'agc_fetch_top_issues.mjs');
  console.log(`
Usage:
  node ${self} [--url "<agc-crash-url>"] [--version "<online-version>"] [--days 7] [--top 5] [--out "<file>"] [--profile "<dir>"] [--headless true] [--debug-dir "<dir>"] [--with-stacks] [--processed-dir "<dir>"] [--skipped-dir "<dir>"] [--gitlab-project "<group/repo>"] [--gitlab-target "<branch>"] [--git-repo "<path>"] [--online-ref "<tag>"] [--summary-only] [--login-only] [--latest-version-only|--no-latest-version-only]

Examples:
  # Fetch top 5 issues in last 7 days
  node ${self} --days 7 --top 5 --with-stacks --out "/tmp/agc_top_issues.json"

  # Fetch top issues and try to extract stack traces for each
  node ${self} --days 7 --top 5 --with-stacks --out "/tmp/agc_top_issues_with_stacks.json"

  # Query AGC-displayed crash rate for a version
  node ${self} --version "1.2.3" --days 7 --summary-only --out "/tmp/agc_crash_rate.json"

Notes:
  - Requires Playwright. If missing, install it:
      npm i -g playwright
      playwright install chromium
  - For unattended login, set AGC_ACCOUNT and AGC_PASSWORD in the process environment.
  - If unattended login fails or Huawei requires MFA/captcha, a visible login window opens automatically.
`);
}

function parseArgs(argv) {
  const out = {
    url: process.env.AGC_URL || DEFAULT_AGC_URL,
    days: 7,
    top: 5,
    outFile: '',
    // Login cookies must never be stored inside the Git repository.
    profileDir:
      process.env.AGC_PROFILE_DIR ||
      path.join(os.homedir(), 'Library/Application Support/YCMathHarmony/agc-playwright-profile'),
    headless: true,
    debugDir: '',
    withStacks: false,
    processedDir: '',
    skippedDir: '',
    gitlabProject: '',
    gitlabTarget: '',
    gitRepo: '',
    onlineRef: '',
    latestVersionOnly: true,
    version: '',
    summaryOnly: false,
    loginOnly: false,
  };

  for (let i = 2; i < argv.length; i++) {
    const a = argv[i];
    if (a === '-h' || a === '--help') {
      out.help = true;
      return out;
    }
    if (a === '--url') {
      out.url = argv[++i] ?? '';
      continue;
    }
    if (a === '--days') {
      out.days = Number(argv[++i] ?? 7);
      continue;
    }
    if (a === '--top') {
      out.top = Number(argv[++i] ?? 5);
      continue;
    }
    if (a === '--version') {
      out.version = argv[++i] ?? '';
      continue;
    }
    if (a === '--out') {
      out.outFile = argv[++i] ?? '';
      continue;
    }
    if (a === '--profile') {
      out.profileDir = argv[++i] ?? out.profileDir;
      continue;
    }
    if (a === '--headless') {
      const v = (argv[++i] ?? '').toLowerCase();
      out.headless = v === 'true' || v === '1' || v === 'yes';
      continue;
    }
    if (a === '--debug-dir') {
      out.debugDir = argv[++i] ?? '';
      continue;
    }
    if (a === '--with-stacks') {
      out.withStacks = true;
      continue;
    }
    if (a === '--processed-dir') {
      out.processedDir = argv[++i] ?? '';
      continue;
    }
    if (a === '--skipped-dir') {
      out.skippedDir = argv[++i] ?? '';
      continue;
    }
    if (a === '--gitlab-project') {
      out.gitlabProject = argv[++i] ?? '';
      continue;
    }
    if (a === '--gitlab-target') {
      out.gitlabTarget = argv[++i] ?? '';
      continue;
    }
    if (a === '--git-repo') {
      out.gitRepo = argv[++i] ?? '';
      continue;
    }
    if (a === '--online-ref') {
      out.onlineRef = argv[++i] ?? '';
      continue;
    }
    if (a === '--summary-only') {
      out.summaryOnly = true;
      continue;
    }
    if (a === '--login-only') {
      out.loginOnly = true;
      continue;
    }
    if (a === '--latest-version-only') {
      out.latestVersionOnly = true;
      continue;
    }
    if (a === '--no-latest-version-only') {
      out.latestVersionOnly = false;
      continue;
    }
    console.error(`Unknown arg: ${a}`);
    out.help = true;
    return out;
  }
  return out;
}

function ensureDir(p) {
  fs.mkdirSync(p, { recursive: true });
}

function sha1(s) {
  return crypto.createHash('sha1').update(s).digest('hex');
}

/** Prefer real host browser cache; Cursor sandbox may force a temp PLAYWRIGHT_BROWSERS_PATH that is empty. */
function resolveBrowsersPath() {
  const homeCache = path.join(os.homedir(), 'Library/Caches/ms-playwright');
  const envPath = process.env.PLAYWRIGHT_BROWSERS_PATH;
  const candidates = [homeCache, envPath, path.join(os.homedir(), '.cache/ms-playwright')].filter(Boolean);
  for (const c of candidates) {
    if (
      fs.existsSync(c) &&
      fs.readdirSync(c, { withFileTypes: true }).some((entry) => entry.isDirectory() && entry.name.startsWith('chromium-'))
    ) {
      process.env.PLAYWRIGHT_BROWSERS_PATH = c;
      return c;
    }
  }
  if (fs.existsSync(homeCache)) {
    process.env.PLAYWRIGHT_BROWSERS_PATH = homeCache;
    return homeCache;
  }
  return envPath || homeCache;
}

/**
 * Cursor/sandbox may resolve host as mac-x64 while browsers are mac-arm64.
 * Return an absolute executablePath when default lookup would fail.
 */
function resolveChromiumExecutable(browsersPath, headless) {
  if (!browsersPath || !fs.existsSync(browsersPath)) return undefined;

  const arch = process.arch; // arm64 | x64
  const prefer = arch === 'arm64' ? ['arm64', 'x64'] : ['x64', 'arm64'];
  const dirs = fs.readdirSync(browsersPath, { withFileTypes: true }).filter((entry) => entry.isDirectory());
  const headlessDirs = dirs
    .filter((entry) => entry.name.startsWith('chromium_headless_shell-'))
    .sort((a, b) => b.name.localeCompare(a.name, undefined, { numeric: true }));
  const chromiumDirs = dirs
    .filter((entry) => /^chromium-\d+$/.test(entry.name))
    .sort((a, b) => b.name.localeCompare(a.name, undefined, { numeric: true }));

  const headlessCandidates = headlessDirs.flatMap((entry) =>
    prefer.map((a) =>
      path.join(browsersPath, entry.name, `chrome-headless-shell-mac-${a}`, 'chrome-headless-shell'),
    ),
  );
  const fullCandidates = chromiumDirs.flatMap((entry) =>
    prefer.map((a) =>
      path.join(
        browsersPath,
        entry.name,
        `chrome-mac-${a}`,
        'Google Chrome for Testing.app',
        'Contents/MacOS/Google Chrome for Testing',
      ),
    ),
  );

  // Prefer full Chromium because Huawei login and AGC are complex SPAs.
  const list = [...fullCandidates, ...headlessCandidates];
  for (const p of list) {
    if (fs.existsSync(p)) return p;
  }

  return undefined;
}

async function tryAutoLogin(page) {
  const keychain = (service) => {
    try {
      const args = ['find-generic-password', '-s', service];
      if (process.env.USER) args.push('-a', process.env.USER);
      args.push('-w');
      return execFileSync('security', args, {
        encoding: 'utf-8',
        stdio: ['ignore', 'pipe', 'ignore'],
      }).trim();
    } catch (_) {
      return '';
    }
  };
  const account =
    process.env.AGC_ACCOUNT || process.env.AGC_EMAIL || keychain('YCMathHarmony AGC Account');
  const password = process.env.AGC_PASSWORD || keychain('YCMathHarmony AGC Password');
  if (!account || !password) return false;

  // Huawei ID may render the form in an iframe or use a two-step account/password flow.
  try {
    await page.waitForTimeout(2000);
    const userSelectors = [
      'input[placeholder*="手机号/邮件地址/账号名"]',
      'input[placeholder*="账号"]',
      'input[placeholder*="手机"]',
      'input[placeholder*="邮箱"]',
      'input[name="userAccount"]',
      'input[type="email"]',
      'input[type="text"]',
      '#userAccount',
    ];
    const passSelectors = [
      'input[placeholder="密码"]',
      'input[name="password"]',
      'input[type="password"]',
      '#password',
    ];

    const scopes = () => [page, ...page.frames().filter((frame) => frame !== page.mainFrame())];
    const fillFirst = async (selectors, value) => {
      for (const scope of scopes()) {
        for (const selector of selectors) {
          const matches = scope.locator(selector);
          const count = await matches.count();
          for (let index = 0; index < count; index++) {
            const locator = matches.nth(index);
            const visible = await locator.isVisible().catch(() => false);
            if (!visible) continue;
            await locator.fill(value, { timeout: 3000 });
            return { scope, locator };
          }
        }
      }
      return null;
    };

    const loginField = await fillFirst(userSelectors, account);
    if (!loginField) return false;

    let passwordField = await fillFirst(passSelectors, password);
    if (!passwordField) {
      const nextButton = loginField.scope.getByRole('button', { name: /下一步|Next|继续|Continue/i }).first();
      if (await nextButton.count()) {
        await nextButton.click({ timeout: 3000 });
      } else {
        await loginField.locator.press('Enter').catch(() => {});
      }
      await page.waitForTimeout(3000);
      passwordField = await fillFirst(passSelectors, password);
    }
    if (!passwordField) return false;

    const btn = passwordField.scope.getByRole('button', { name: /登录|登 录|Login|Sign in/i }).first();
    if (await btn.count()) {
      await btn.click({ timeout: 3000 });
    } else {
      const loginText = passwordField.scope.getByText(/^\s*(登录|Login|Sign in)\s*$/i).last();
      if ((await loginText.count()) && (await loginText.isVisible().catch(() => false))) {
        await loginText.click({ timeout: 3000 });
      } else {
        const submit = passwordField.scope.locator('input[type="submit"]:visible').first();
        if (await submit.count()) {
          await submit.click({ timeout: 3000 });
        } else {
          await passwordField.locator.press('Enter').catch(() => {});
        }
      }
    }
    await page.waitForTimeout(8000);
    return true;
  } catch (_) {
    return false;
  }
}

function childExitCode(error, fallback = 1) {
  return Number.isInteger(error?.status) ? error.status : fallback;
}

async function openInteractiveLoginAndRetry(args, context) {
  await context.close().catch(() => {});
  console.log('INFO: AGC 自动登录失败或需要人机验证，正在打开登录窗口。');

  try {
    execFileSync(
      process.execPath,
      [
        process.argv[1],
        '--url',
        args.url,
        '--profile',
        args.profileDir,
        '--login-only',
        '--headless',
        'false',
      ],
      { env: process.env, stdio: 'inherit' },
    );
  } catch (error) {
    console.error('ERROR: AGC 可视化登录未完成');
    process.exit(childExitCode(error, 3));
  }

  console.log('INFO: AGC 登录状态已更新，自动重试原任务。');
  try {
    execFileSync(process.execPath, [process.argv[1], ...process.argv.slice(2)], {
      env: { ...process.env, AGC_INTERACTIVE_LOGIN_RETRIED: '1' },
      stdio: 'inherit',
    });
  } catch (error) {
    process.exit(childExitCode(error));
  }
  process.exit(0);
}

function safeJsonWrite(file, obj) {
  ensureDir(path.dirname(file));
  fs.writeFileSync(file, JSON.stringify(obj, null, 2), 'utf-8');
}

export function scoreIssueListCandidate(json) {
  // Heuristic scorer: try to find an array of objects that looks like "crash issues list".
  // We don't know Huawei's internal response schema; this is best-effort.
  const candidates = [];

  function walk(node, keyPath) {
    if (!node) return;
    if (
      Array.isArray(node)
      && node.length === 0
      && /(?:crashCluster|crash|fault|issue)[A-Za-z0-9_.]*(?:list|records|rows)$/i.test(keyPath)
    ) {
      candidates.push({ score: 10, keyPath, length: 0, sampleKeys: [] });
    }
    if (Array.isArray(node) && node.length >= 1 && node.every((x) => x && typeof x === 'object' && !Array.isArray(x))) {
      const sample = node[0];
      const keys = Object.keys(sample);
      const hasCountKey = keys.some((k) => /count|次数|crash/i.test(k));
      const hasNameKey = keys.some((k) => /name|title|问题|issue|faultCharacteristic|faultStack/i.test(k));
      const hasTimeKey = keys.some((k) => /time|date|last|最近/i.test(k));
      const hasIdKey = keys.some((k) => /id|hash|key|faultCharacteristic/i.test(k));
      let score = 0;
      if (hasCountKey) score += 3;
      if (hasNameKey) score += 3;
      if (hasTimeKey) score += 1;
      if (hasIdKey) score += 1;
      if (
        keys.includes('faultCharacteristic') &&
        keys.includes('faultCount') &&
        keys.some((key) => /appVersion/.test(key))
      ) {
        score += 10;
      }
      // Bonus if array is not too huge (a single page)
      if (node.length <= 200) score += 1;
      if (score >= 5) {
        candidates.push({ score, keyPath, length: node.length, sampleKeys: keys.slice(0, 15) });
      }
    }

    if (Array.isArray(node)) {
      node.forEach((x, idx) => walk(x, `${keyPath}[${idx}]`));
      return;
    }
    if (typeof node === 'object') {
      for (const [k, v] of Object.entries(node)) {
        walk(v, keyPath ? `${keyPath}.${k}` : k);
      }
    }
  }

  walk(json, '');
  candidates.sort((a, b) => b.score - a.score);
  return candidates[0] ?? null;
}

function getByPath(obj, keyPath) {
  if (!keyPath) return obj;
  // keyPath like "data.list[0].items"
  let cur = obj;
  const parts = keyPath.split('.').filter(Boolean);
  for (const p of parts) {
    const m = p.match(/^(.+)\[(\d+)\]$/);
    if (m) {
      const key = m[1];
      const idx = Number(m[2]);
      cur = cur?.[key]?.[idx];
    } else {
      cur = cur?.[p];
    }
    if (cur === undefined || cur === null) return cur;
  }
  return cur;
}

function parseVersionParts(v) {
  if (!v) return null;
  const s = String(v).trim();
  if (!s) return null;
  const m = s.match(/(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?/);
  if (!m) return null;
  const parts = [m[1], m[2], m[3], m[4]]
    .filter((x) => x !== undefined && x !== '')
    .map((x) => Number(x));
  if (!parts.length || parts.some((n) => !Number.isFinite(n))) return null;
  return parts;
}

function compareVersionParts(a, b) {
  const len = Math.max(a.length, b.length);
  for (let i = 0; i < len; i++) {
    const av = a[i] ?? 0;
    const bv = b[i] ?? 0;
    if (av !== bv) return av > bv ? 1 : -1;
  }
  return 0;
}

function findLikelyStackStrings(json) {
  const stacks = [];
  const seen = new Set();
  const parsedStrings = new Set();

  function addStack(value) {
    const key = sha1(value);
    if (!seen.has(key)) {
      seen.add(key);
      stacks.push(value);
    }
  }

  function looksLikeStack(s) {
    if (typeof s !== 'string') return false;
    const t = s.trim();
    if (t.length < 180) return false;
    // Common patterns:
    // - "at com.xxx" style
    // - ".ets:<line>" for ArkTS
    // - "java.lang." exception lines
    if (/(\bat\b\s+[\w.$/]+\(.*\))/.test(t)) return true;
    if (/\.ets:\d+/.test(t)) return true;
    if (/(?:^|\n)#\d+\s+pc\s+[0-9a-f]+\s+/i.test(t)) return true;
    if (/SIGSEGV|SEGV_MAPERR|faultThreadInfo/.test(t)) return true;
    if (/java\.lang\.\w+/.test(t)) return true;
    if (/TypeError|ReferenceError|RangeError|NullPointerException/.test(t)) return true;
    return false;
  }

  function walk(node) {
    if (!node) return;
    if (typeof node === 'string') {
      if (looksLikeStack(node)) {
        addStack(node);
      }
      const trimmed = node.trim();
      if (
        (trimmed.startsWith('{') || trimmed.startsWith('[')) &&
        !parsedStrings.has(trimmed)
      ) {
        parsedStrings.add(trimmed);
        try {
          walk(JSON.parse(trimmed));
        } catch (_) {}
      }
      return;
    }
    if (Array.isArray(node)) {
      for (const x of node) walk(x);
      return;
    }
    if (typeof node === 'object') {
      if (Array.isArray(node.faultThreadInfo?.faultThread)) {
        addStack(JSON.stringify(node));
      }
      for (const v of Object.values(node)) walk(v);
    }
  }

  walk(json);
  // prefer longer stack (often more complete)
  stacks.sort((a, b) => b.length - a.length);
  return stacks;
}

async function findLikelyStacksInLivePage(page) {
  const stacks = [];
  const seen = new Set();
  const scopes = [page, ...page.frames().filter((frame) => frame !== page.mainFrame())];

  for (const scope of scopes) {
    const texts = await scope
      .locator('pre, code, textarea, [class*="stack" i], [class*="trace" i]')
      .allInnerTexts()
      .catch(() => []);
    const bodyText = await scope.locator('body').innerText().catch(() => '');
    const scriptTexts = await scope.locator('script').allTextContents().catch(() => []);

    for (const text of [...texts, bodyText, ...scriptTexts]) {
      for (const stack of findLikelyStackStrings(text)) {
        const key = sha1(stack);
        if (seen.has(key)) continue;
        seen.add(key);
        stacks.push(stack);
      }
    }
  }

  stacks.sort((a, b) => b.length - a.length);
  return stacks;
}

async function bestEffortClickIssue(page, issue) {
  const identifiers = [issue?.id, issue?.title].filter((value) => typeof value === 'string' && value);
  if (!identifiers.length) return false;

  for (let pageIndex = 0; pageIndex < 10; pageIndex++) {
    for (const scope of [page, ...page.frames().filter((frame) => frame !== page.mainFrame())]) {
      for (const identifier of identifiers) {
        const matches = scope.getByText(identifier, { exact: true });
        const count = await matches.count();
        for (let index = 0; index < count; index++) {
          const match = matches.nth(index);
          if (!(await match.isVisible().catch(() => false))) continue;
          const row = match.locator('xpath=ancestor::tr[1]');
          const view = row.getByText('查看', { exact: true });
          if ((await view.count()) && (await view.first().isVisible().catch(() => false))) {
            await view.first().click({ timeout: 3000 });
          } else {
            await match.click({ timeout: 3000 });
          }
          return true;
        }
      }
    }

    let advanced = false;
    for (const scope of [page, ...page.frames().filter((frame) => frame !== page.mainFrame())]) {
      const next = scope.locator('.el-pagination .btn-next:not([disabled])').first();
      if ((await next.count()) && (await next.isVisible().catch(() => false))) {
        await next.click({ timeout: 3000 });
        await page.waitForTimeout(1500);
        advanced = true;
        break;
      }
    }
    if (!advanced) break;
  }
  return false;
}

function agcScopes(page) {
  return [page, ...page.frames().filter((frame) => frame !== page.mainFrame())];
}

async function agcBodyText(page) {
  const parts = [];
  for (const scope of agcScopes(page)) {
    parts.push(await scope.locator('body').innerText().catch(() => ''));
  }
  return parts.join('\n');
}

function teamNameVariants(teamName) {
  const half = teamName.replaceAll('（', '(').replaceAll('）', ')');
  const full = teamName.replaceAll('(', '（').replaceAll(')', '）');
  return [...new Set([teamName, half, full])];
}

function accountMenuOpen(text) {
  return /切换帐号\/团队|切换账号\/团队|切换团队|退出登录|退出帐号|退出账号/.test(text);
}

function projectIdFromUrl(url) {
  const value = String(url || '');
  const hash = value.match(/#\/myProject\/(\d+)/);
  if (hash) return hash[1];
  const query = value.match(/[?&]projectId=(\d+)/);
  return query?.[1] || '';
}

function isInsideAgcProject(url) {
  return Boolean(projectIdFromUrl(url) || /#\/app\/\d+/.test(String(url || '')));
}

async function clickVisible(page, locatorFactory, { pick = 'first' } = {}) {
  const candidates = [];
  for (const scope of agcScopes(page)) {
    const matches = locatorFactory(scope);
    const count = await matches.count().catch(() => 0);
    for (let index = 0; index < count; index++) {
      const match = matches.nth(index);
      if (await match.isVisible().catch(() => false)) candidates.push(match);
    }
  }
  if (!candidates.length) return false;
  const match = pick === 'last' ? candidates[candidates.length - 1] : candidates[0];
  return match.click({ timeout: 3000 }).then(() => true).catch(() => false);
}

async function openAccountMenu(page) {
  if (accountMenuOpen(await agcBodyText(page))) return true;

  const openedHeader = await clickVisible(
    page,
    (scope) => scope.locator('.el-dropdown.header-user, .header-user .user-dropdown'),
    { pick: 'last' },
  );
  if (openedHeader) {
    await page.waitForTimeout(800);
    if (accountMenuOpen(await agcBodyText(page))) return true;
  }

  const opened = await clickVisible(
    page,
    (scope) =>
      scope.locator(
        [
          'header .el-dropdown',
          '[class*="header"] .el-dropdown',
          '[class*="Header"] .el-dropdown',
          '[class*="avatar"]',
          '[class*="Avatar"]',
          '[class*="userInfo"]',
          '[class*="user-info"]',
        ].join(', '),
      ),
    { pick: 'last' },
  );
  if (opened) {
    await page.waitForTimeout(800);
    if (accountMenuOpen(await agcBodyText(page))) return true;
  }

  for (const scope of agcScopes(page)) {
    const clicked = await scope
      .evaluate(() => {
        const nodes = [...document.querySelectorAll('a, button, div, span, img')];
        const visible = nodes.filter((el) => {
          const rect = el.getBoundingClientRect();
          const style = getComputedStyle(el);
          return (
            rect.width >= 16 &&
            rect.height >= 16 &&
            rect.width <= 280 &&
            rect.top >= 0 &&
            rect.bottom <= 96 &&
            rect.right >= window.innerWidth - 280 &&
            style.visibility !== 'hidden' &&
            style.display !== 'none' &&
            style.pointerEvents !== 'none'
          );
        });
        visible.sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right);
        const target = visible[0];
        if (!target) return false;
        target.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }));
        return true;
      })
      .catch(() => false);
    if (!clicked) continue;
    await page.waitForTimeout(800);
    if (accountMenuOpen(await agcBodyText(page))) return true;
  }
  return false;
}

async function menuItemIsCurrentTeam(page, teamName) {
  for (const name of teamNameVariants(teamName)) {
    for (const scope of agcScopes(page)) {
      const items = scope.locator('.el-dropdown-menu__item, [role="menuitem"]').filter({ hasText: name });
      const count = await items.count().catch(() => 0);
      for (let index = 0; index < count; index++) {
        const item = items.nth(index);
        if (!(await item.isVisible().catch(() => false))) continue;
        const className = (await item.getAttribute('class').catch(() => '')) || '';
        const text = (await item.innerText().catch(() => '')) || '';
        if (/is-active|selected|checked|current/.test(className) || /[√✓✔]/.test(text)) return true;
      }
    }
  }
  return false;
}

async function readCurrentTeam(page) {
  for (const scope of agcScopes(page)) {
    const team = scope.locator('.user-team').first();
    if (!(await team.count().catch(() => 0))) continue;
    const title = ((await team.getAttribute('title').catch(() => '')) || '').trim();
    const text = ((await team.innerText().catch(() => '')) || '').replace(/\s+/g, ' ').trim();
    return title || text;
  }
  return '';
}

function isSameTeam(actual, teamName) {
  const compact = (value) => (value || '').replace(/\s+/g, '');
  const current = compact(actual);
  return teamNameVariants(teamName).some((name) => compact(name) === current);
}

async function clickTeamInMenu(page, teamName) {
  const expander = page.locator('.el-dropdown__popper .sub-menu, .base-header__dropdown .sub-menu').first();
  if ((await expander.count().catch(() => 0)) && (await expander.isVisible().catch(() => false))) {
    await expander.click({ timeout: 3000 }).catch(() => {});
    await page.waitForTimeout(600);
  }

  const names = teamNameVariants(teamName);
  for (const scope of agcScopes(page)) {
    const clicked = await scope
      .evaluate((wanted) => {
        const compact = (value) => (value || '').replace(/\s+/g, '');
        const targets = new Set(wanted.map((name) => compact(name)));
        const root = document.querySelector('.team-collapse') || document.querySelector('.el-dropdown__popper');
        if (!root) return false;
        const nodes = [...root.querySelectorAll('div, span, li, p, a')].filter((el) => targets.has(compact(el.innerText || '')));
        nodes.sort((a, b) => (a.innerText || '').length - (b.innerText || '').length);
        const el = nodes.find((node) => node.getBoundingClientRect().height > 0);
        if (!el) return false;
        el.click();
        return true;
      }, names)
      .catch(() => false);
    if (clicked) return true;
  }

  for (const name of teamNameVariants(teamName)) {
    const clicked = await clickVisible(page, (scope) =>
      scope.locator('.el-dropdown-menu__item, .el-dropdown-menu li, [role="menuitem"]').filter({ hasText: name }),
    );
    if (clicked) return true;
  }

  for (const name of teamNameVariants(teamName)) {
    for (const scope of agcScopes(page)) {
      const clicked = await scope
        .evaluate((wanted) => {
          const compact = (value) => (value || '').replace(/\s+/g, '');
          const target = compact(wanted);
          const nodes = [...document.querySelectorAll('a, button, li, div, span')].filter((el) => {
            const text = compact(el.innerText || '');
            if (!text.includes(target) || text.length > target.length + 6) return false;
            const rect = el.getBoundingClientRect();
            const style = getComputedStyle(el);
            return rect.top > 48 && rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
          });
          nodes.sort((a, b) => (a.innerText || '').length - (b.innerText || '').length);
          const el = nodes[0];
          if (!el) return false;
          el.click();
          return true;
        }, name)
        .catch(() => false);
      if (clicked) return true;
    }
  }
  return false;
}

async function selectAgcTeam(page, teamName) {
  const currentTeam = await readCurrentTeam(page);
  if (isSameTeam(currentTeam, teamName)) {
    console.log(`INFO: AGC 当前团队已是「${teamName}」`);
    return;
  }

  const pickerAlreadyOpen = /选择团队|请选择.*团队/.test(await agcBodyText(page)) || accountMenuOpen(await agcBodyText(page));
  if (!pickerAlreadyOpen) {
    const opened = await openAccountMenu(page);
    if (!opened) {
      throw new Error(`无法打开 AGC 右上角账号菜单，不能进入团队「${teamName}」`);
    }
  }

  if (await menuItemIsCurrentTeam(page, teamName)) {
    console.log(`INFO: AGC 当前团队已是「${teamName}」`);
    await page.keyboard.press('Escape').catch(() => {});
    await page.waitForTimeout(500);
    return;
  }

  const clicked = await clickTeamInMenu(page, teamName);
  if (!clicked) {
    throw new Error(`AGC 账号菜单中未找到团队「${teamName}」`);
  }
  console.log(`INFO: 已切换 AGC 团队到「${teamName}」`);
  await page.waitForLoadState('domcontentloaded', { timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(4000);
}

async function clickAppEntry(page, appName) {
  for (const scope of agcScopes(page)) {
    const matches = scope.getByText(appName, { exact: false });
    const count = await matches.count().catch(() => 0);
    for (let index = 0; index < count; index++) {
      const match = matches.nth(index);
      if (!(await match.isVisible().catch(() => false))) continue;
      const card = match.locator(
        'xpath=ancestor::*[self::a or @role="button" or contains(@class,"card") or contains(@class,"project")][1]',
      );
      const target = (await card.count().catch(() => 0)) ? card.first() : match;
      const clicked = await target.click({ timeout: 3000 }).then(() => true).catch(() => false);
      if (clicked) return true;
    }
  }
  return false;
}

async function waitForInsideProject(page, timeoutMs) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (isInsideAgcProject(page.url())) return page.url();
    const frameUrl = page.frames().map((frame) => frame.url()).find((url) => isInsideAgcProject(url));
    if (frameUrl) return frameUrl;
    await page.waitForTimeout(500);
  }
  return '';
}

async function isTargetAppOpen(page, appName) {
  const text = (await agcBodyText(page)).replace(/\s+/g, '');
  const url = page.url();
  if (text.includes(appName.replace(/\s+/g, ''))) return true;
  return (
    appName.includes('洋葱学园') &&
    /#\/app\/\d+/.test(url) &&
    text.includes('洋葱学园') &&
    text.includes('com.yangcong345.math')
  );
}

async function clickHarmonyAppRow(page, appName) {
  if (await clickAppEntry(page, appName)) return true;
  for (const scope of agcScopes(page)) {
    const rows = scope.locator('tr');
    const count = await rows.count().catch(() => 0);
    for (let index = 0; index < count; index++) {
      const row = rows.nth(index);
      const text = ((await row.innerText().catch(() => '')) || '').replace(/\s+/g, ' ');
      if (!/HarmonyOS|鸿蒙/.test(text)) continue;
      if (/教师|合作校/.test(text)) continue;
      if (!text.includes('洋葱学园') && !text.includes(appName)) continue;
      const link = row.getByText('洋葱学园', { exact: true }).first();
      if (!(await link.count().catch(() => 0))) continue;
      const clicked = await link.click({ timeout: 3000 }).then(() => true).catch(() => false);
      if (clicked) return true;
    }
  }
  return false;
}

async function openAgcApp(page, appName, projectUrl) {
  const appDeadline = Date.now() + 8000;
  while (Date.now() < appDeadline) {
    if (await isTargetAppOpen(page, appName)) {
      console.log(`INFO: 已进入应用「${appName}」`);
      return;
    }
    await page.waitForTimeout(500);
  }

  console.log(`INFO: 正在应用列表中查找「${appName}」`);
  if (!(await agcBodyText(page)).includes('所有应用')) {
    await clickVisible(page, (scope) => scope.getByText('开发者管理', { exact: true }));
    await page.waitForTimeout(2500);
  }
  const clickedFromList = await clickHarmonyAppRow(page, appName);
  if (clickedFromList) {
    await page.waitForTimeout(4000);
    if (await isTargetAppOpen(page, appName)) {
      console.log(`INFO: 已进入应用「${appName}」`);
      return;
    }
  }

  console.log(`INFO: 正在团队项目列表中查找应用「${appName}」`);
  await page.goto(AGC_PROJECT_LIST_URL, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await page.waitForTimeout(2500);

  const searchSelectors = [
    'input[placeholder*="搜索"]',
    'input[placeholder*="项目名称"]',
    'input[placeholder*="项目"]',
    'input[placeholder*="应用"]',
  ];
  let searched = false;
  for (const scope of agcScopes(page)) {
    if (searched) break;
    for (const selector of searchSelectors) {
      const input = scope.locator(`${selector}:visible`).first();
      if (!(await input.count().catch(() => 0))) continue;
      await input.fill(appName, { timeout: 3000 }).catch(() => {});
      await input.press('Enter').catch(() => {});
      searched = true;
      await page.waitForTimeout(1200);
      break;
    }
  }

  const clicked = await clickAppEntry(page, appName);
  if (clicked) {
    const enteredUrl = await waitForInsideProject(page, 15000);
    if (enteredUrl) {
      console.log(`INFO: 已进入应用「${appName}」`);
      return;
    }
  }

  if (projectUrl) {
    console.log(`INFO: 项目列表未进入「${appName}」，改用已确认的项目地址`);
    await page.goto(projectUrl, { waitUntil: 'domcontentloaded', timeout: 120000 });
    await page.waitForTimeout(3000);
    const enteredUrl = (await waitForInsideProject(page, 8000)) || page.url();
    const expectedProject = projectIdFromUrl(projectUrl);
    const actualProject = projectIdFromUrl(enteredUrl);
    const text = await agcBodyText(page);
    if (expectedProject && actualProject === expectedProject && (text.includes(appName) || isInsideAgcProject(enteredUrl))) {
      console.log(`INFO: 已通过项目地址进入应用「${appName}」`);
      return;
    }
  }

  throw new Error(`切换团队后未找到应用「${appName}」`);
}

async function enterAgcTeamAndApp(page, projectUrl) {
  const teamName = process.env.AGC_TEAM_NAME || DEFAULT_AGC_TEAM_NAME;
  const appName = process.env.AGC_APP_NAME || DEFAULT_AGC_APP_NAME;
  await selectAgcTeam(page, teamName);
  await openAgcApp(page, appName, projectUrl);
}

async function crashDashboardVisible(page) {
  for (const scope of agcScopes(page)) {
    const text = await scope.locator('body').innerText().catch(() => '');
    if (/崩溃率|崩溃问题|崩溃次数/.test(text)) return true;
  }
  return false;
}

async function navigateToCrashPage(page) {
  if (await crashDashboardVisible(page)) return;

  const clickFirstVisible = async (texts) => {
    for (const text of texts) {
      for (const scope of agcScopes(page)) {
        const matches = scope.getByText(text, { exact: true });
        const count = await matches.count();
        for (let index = 0; index < count; index++) {
          const match = matches.nth(index);
          if (!(await match.isVisible().catch(() => false))) continue;
          await match.click({ timeout: 3000 }).catch(() => {});
          return true;
        }
      }
    }
    return false;
  };

  const menuDeadline = Date.now() + 10000;
  while (Date.now() < menuDeadline && !/质量和运维|故障分析/.test(await agcBodyText(page))) {
    await page.waitForTimeout(400);
  }
  await clickFirstVisible(['质量和运维', '质量', '质量分析']);
  await page.waitForTimeout(800);
  await clickFirstVisible(['故障分析', '崩溃分析']);
  await page.waitForTimeout(1500);
  await clickFirstVisible(['崩溃', 'Crash', '崩溃服务']);
  await page.waitForTimeout(4000);
}

async function selectVersionFilter(page, version, versionCode = '') {
  if (!version) return false;
  const triggers = ['应用版本：', '应用版本:', '应用版本', '版本筛选', '版本'];
  let triggerClicked = false;
  for (const label of triggers) {
    for (const scope of [page, ...page.frames().filter((frame) => frame !== page.mainFrame())]) {
      const triggersForLabel = scope.getByText(label, { exact: false });
      const count = await triggersForLabel.count();
      for (let index = 0; index < count; index++) {
        const trigger = triggersForLabel.nth(index);
        if (!(await trigger.isVisible().catch(() => false))) continue;
        const input = trigger.locator('xpath=following::input[@placeholder="请选择"][1]');
        let clicked = false;
        if ((await input.count()) && (await input.isVisible().catch(() => false))) {
          const cascader = input.locator(
            'xpath=ancestor::*[contains(concat(" ", normalize-space(@class), " "), " el-cascader ")][1]',
          );
          const clickTarget = (await cascader.count()) ? cascader : input;
          clicked = await clickTarget
            .click({ timeout: 2500 })
            .then(() => true)
            .catch(() => false);
        } else {
          clicked = await trigger
            .click({ timeout: 2500 })
            .then(() => true)
            .catch(() => false);
        }
        if (!clicked) continue;
        await page.waitForTimeout(2000);
        triggerClicked = true;
        break;
      }
      if (triggerClicked) break;
    }
    if (triggerClicked) break;
  }

  for (const scope of [page, ...page.frames().filter((frame) => frame !== page.mainFrame())]) {
    const matches = scope.getByText(version, { exact: true });
    const count = await matches.count();
    for (let index = count - 1; index >= 0; index--) {
      const exact = matches.nth(index);
      if (!(await exact.isVisible().catch(() => false))) continue;
      const node = exact.locator(
        'xpath=ancestor::*[contains(concat(" ", normalize-space(@class), " "), " el-cascader-node ")][1]',
      );
      if (versionCode) {
        await exact.click({ timeout: 3000 });
        await page.waitForTimeout(700);
        for (const childScope of [page, ...page.frames().filter((frame) => frame !== page.mainFrame())]) {
          const codeMatches = childScope.getByText(String(versionCode), { exact: true });
          const codeCount = await codeMatches.count();
          for (let codeIndex = codeCount - 1; codeIndex >= 0; codeIndex--) {
            const code = codeMatches.nth(codeIndex);
            if (!(await code.isVisible().catch(() => false))) continue;
            const codeNode = code.locator(
              'xpath=ancestor::*[contains(concat(" ", normalize-space(@class), " "), " el-cascader-node ")][1]',
            );
            const codeCheckbox = codeNode
              .locator('.el-checkbox__input, .el-checkbox__inner, input[type="checkbox"]')
              .first();
            if ((await codeCheckbox.count()) && (await codeCheckbox.isVisible().catch(() => false))) {
              await codeCheckbox.click({ timeout: 3000 });
            } else {
              await code.click({ timeout: 3000 });
            }
            await page.keyboard.press('Escape').catch(() => {});
            const queryButton = childScope.getByRole('button', { name: '查询', exact: true });
            if (await queryButton.count()) {
              await queryButton.first().click({ timeout: 3000 });
            }
            await page.waitForTimeout(4000);
            return true;
          }
        }
      }
      const checkbox = node.locator('.el-checkbox__input, .el-checkbox__inner, input[type="checkbox"]').first();
      if ((await checkbox.count()) && (await checkbox.isVisible().catch(() => false))) {
        await checkbox.click({ timeout: 3000 });
      } else {
        await exact.click({ timeout: 3000 });
      }
      await page.keyboard.press('Escape').catch(() => {});
      const queryButton = scope.getByRole('button', { name: '查询', exact: true });
      const queryCount = await queryButton.count();
      for (let buttonIndex = 0; buttonIndex < queryCount; buttonIndex++) {
        const button = queryButton.nth(buttonIndex);
        if (!(await button.isVisible().catch(() => false))) continue;
        await button.click({ timeout: 3000 });
        break;
      }
      await page.waitForTimeout(4000);
      return true;
    }
  }
  return false;
}

function normalizeRate(value) {
  if (typeof value === 'string') {
    const match = value.match(/([0-9]+(?:\.[0-9]+)?)\s*%/);
    if (match) return { raw: value, display: `${match[1]}%` };
    const number = Number(value);
    if (!Number.isFinite(number)) return null;
    value = number;
  }
  if (typeof value !== 'number' || !Number.isFinite(value)) return null;
  const percent = value >= 0 && value <= 1 ? value * 100 : value;
  return { raw: value, display: `${Number(percent.toFixed(4))}%` };
}

function findCrashRateInJson(json) {
  const series = json?.data?.series;
  if (
    Array.isArray(series) &&
    series.length > 0 &&
    series.every((item) => Number.isFinite(Number(item?.count)) && Number.isFinite(Number(item?.startCount)))
  ) {
    const totalCount = series.reduce((sum, item) => sum + Number(item.count), 0);
    const totalStartCount = series.reduce((sum, item) => sum + Number(item.startCount), 0);
    if (totalStartCount > 0) {
      const raw = totalCount / totalStartCount;
      return {
        raw,
        display: `${Number((raw * 100).toFixed(4))}%`,
        source: 'json-series',
        totalCount,
        totalStartCount,
        daily: series,
      };
    }
  }

  const matches = [];
  function walk(node, keyPath) {
    if (!node || typeof node !== 'object') return;
    for (const [key, value] of Object.entries(node)) {
      const nextPath = keyPath ? `${keyPath}.${key}` : key;
      if (/^(crashRate|crash_rate|crashRatio|crash_ratio|崩溃率)$/i.test(key)) {
        const normalized = normalizeRate(value);
        if (normalized) matches.push({ ...normalized, source: 'json', keyPath: nextPath });
      }
      if (value && typeof value === 'object') walk(value, nextPath);
    }
  }
  walk(json, '');
  return matches[0] ?? null;
}

async function findCrashRate(page, captured) {
  const text = await page.locator('body').innerText().catch(() => '');
  const domMatch = text.match(/崩溃率\s*[:：]?\s*([0-9]+(?:\.[0-9]+)?\s*%)/);
  if (domMatch) {
    return { raw: domMatch[1], display: domMatch[1].replace(/\s+/g, ''), source: 'dom' };
  }

  for (let i = captured.length - 1; i >= 0; i--) {
    const rate = findCrashRateInJson(captured[i].json);
    if (rate) return rate;
  }
  return null;
}

async function main() {
  const args = parseArgs(process.argv);
  if (args.help || !args.url) {
    usage();
    process.exit(args.url ? 0 : 2);
  }
  if (!Number.isFinite(args.days) || args.days <= 0) args.days = 7;
  if (!Number.isFinite(args.top) || args.top <= 0) args.top = 5;
  const runId = `${Date.now()}-${crypto.randomBytes(4).toString('hex')}`;
  const runStartedAt = Date.now();
  if (args.outFile) {
    fs.rmSync(args.outFile, { force: true });
  }

  // Playwright may be installed globally (CLI exists) but not resolvable from this repo.
  // We try multiple ways to load it without forcing a local install.
  async function loadPlaywright() {
    try {
      return await import('playwright');
    } catch (_) {
      // ignore
    }

    try {
      const require = createRequire(import.meta.url);
      return require('playwright');
    } catch (_) {
      // ignore
    }

    const roots = [];
    try {
      roots.push(execSync('npm root -g', { encoding: 'utf-8', stdio: ['ignore', 'pipe', 'ignore'] }).trim());
    } catch (_) {}
    try {
      roots.push(execSync('pnpm root -g', { encoding: 'utf-8', stdio: ['ignore', 'pipe', 'ignore'] }).trim());
    } catch (_) {}
    try {
      roots.push(execSync('yarn global dir', { encoding: 'utf-8', stdio: ['ignore', 'pipe', 'ignore'] }).trim());
    } catch (_) {}

    for (const r of roots.filter(Boolean)) {
      try {
        const require = createRequire(import.meta.url);
        const mod = require(path.join(r, 'playwright'));
        return mod;
      } catch (_) {
        // try next
      }
    }

    return null;
  }

  const pw = await loadPlaywright();
  const chromium = pw?.chromium;
  if (!chromium) {
    console.error('ERROR: Playwright module is not resolvable. Attempting auto-install is not available under private npm registry.');
    console.error('Set NODE_PATH to global modules, e.g. NODE_PATH="$(npm root -g)"');
    process.exit(2);
  }

  const browsersPath = resolveBrowsersPath();
  const executablePath = resolveChromiumExecutable(browsersPath, args.headless);
  console.log(`INFO: PLAYWRIGHT_BROWSERS_PATH=${process.env.PLAYWRIGHT_BROWSERS_PATH || ''}`);
  console.log(`INFO: executablePath=${executablePath || '(default)'}`);

  ensureDir(args.profileDir);
  if (args.debugDir) ensureDir(args.debugDir);

  const launchOpts = {
    headless: args.headless,
    args: ['--lang=zh-CN', '--disable-dev-shm-usage'],
    viewport: { width: 1400, height: 900 },
  };
  if (executablePath) launchOpts.executablePath = executablePath;

  let context;
  try {
    context = await chromium.launchPersistentContext(args.profileDir, launchOpts);
  } catch (e) {
    // Retry with full Chromium if headless_shell failed
    const fullExe = resolveChromiumExecutable(browsersPath, false);
    if (fullExe && fullExe !== executablePath) {
      console.log(`INFO: retry launch with full Chromium: ${fullExe}`);
      launchOpts.executablePath = fullExe;
      launchOpts.headless = args.headless;
      context = await chromium.launchPersistentContext(args.profileDir, launchOpts);
    } else {
      throw e;
    }
  }

  const page = await context.newPage();
  const cdpSession = await context.newCDPSession(page).catch(() => null);
  if (!cdpSession) {
    throw new Error('cannot create CDP session to disable browser cache');
  }
  await cdpSession.send('Network.enable');
  await cdpSession.send('Network.setCacheDisabled', { cacheDisabled: true });
  const browserCacheDisabled = true;

  const captured = [];
  const pendingCaptures = new Set();
  let requestVersionFilterApplied = false;
  await page.route('**/agc/edge/apm/**', async (route) => {
    const request = route.request();
    const headers = {
      ...request.headers(),
      'cache-control': 'no-cache, no-store, max-age=0',
      pragma: 'no-cache',
    };
    const postData = request.postData();
    if (!args.version || !postData) {
      await route.continue({ headers });
      return;
    }
    try {
      const body = JSON.parse(postData);
      if (!body?.filters || !Array.isArray(body.filters.app_version)) {
        await route.continue({ headers });
        return;
      }
      body.filters.app_version = [args.version];
      requestVersionFilterApplied = true;
      await route.continue({ headers, postData: JSON.stringify(body) });
    } catch (_) {
      await route.continue({ headers });
    }
  });
  const rawDump = async (res, json) => {
    const record = {
      url: res.url(),
      status: res.status(),
      ts: Date.now(),
      requestBody: res.request().postData() || null,
    };
    captured.push({ record, json });

    if (args.debugDir) {
      const base = sha1(res.url());
      const file = path.join(args.debugDir, `${base}.json`);
      try {
        safeJsonWrite(file, { meta: record, json });
      } catch (_) {
        // ignore
      }
    }
  };

  page.on('response', (res) => {
    const capture = (async () => {
      try {
        const req = res.request();
        const rt = req.resourceType();
        if (rt !== 'xhr' && rt !== 'fetch') return;
        const json = await res.json();
        await rawDump(res, json);
      } catch (_) {
        // ignore
      }
    })();
    pendingCaptures.add(capture);
    void capture.finally(() => pendingCaptures.delete(capture));
  });

  async function flushCapturedResponses(timeoutMs = 10000) {
    const deadline = Date.now() + timeoutMs;
    while (pendingCaptures.size && Date.now() < deadline) {
      const pending = [...pendingCaptures];
      await Promise.race([
        Promise.allSettled(pending),
        new Promise((resolve) => setTimeout(resolve, 250)),
      ]);
    }
  }

  console.log(`Opening: ${args.url}`);
  await page.goto(args.url, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await page.waitForTimeout(1500);

  const loginAttempted = await tryAutoLogin(page);
  if (loginAttempted) {
    console.log('INFO: attempted AGC login from environment credentials');
    await page.goto(args.url, { waitUntil: 'domcontentloaded', timeout: 120000 }).catch(() => {});
    await page.waitForTimeout(4000);
  }

  const authenticationRequired = async () => {
    if (/login|auth|oauth/i.test(page.url())) return true;
    for (const scope of [page, ...page.frames().filter((frame) => frame !== page.mainFrame())]) {
      const passwordInputs = scope.locator('input[type="password"]');
      const count = await passwordInputs.count();
      for (let index = 0; index < count; index++) {
        if (await passwordInputs.nth(index).isVisible().catch(() => false)) return true;
      }
    }
    return false;
  };

  if (args.loginOnly) {
    console.log('INFO: 请在浏览器中完成华为账号登录，窗口将在登录成功后自动关闭。');
    const deadline = Date.now() + 10 * 60 * 1000;
    while (Date.now() < deadline) {
      if (!(await authenticationRequired())) {
        await page.waitForTimeout(3000);
        await context.close();
        console.log(`LOGIN_OK: session saved to ${args.profileDir}`);
        return;
      }
      await page.waitForTimeout(1000);
    }
    await context.close();
    throw new Error('Timed out waiting for AGC login');
  }

  const currentUrl = page.url();
  const loginFormVisible = await authenticationRequired();
  if (loginFormVisible || /login|auth|oauth/i.test(currentUrl)) {
    if (process.env.AGC_INTERACTIVE_LOGIN_RETRIED !== '1') {
      await openInteractiveLoginAndRetry(args, context);
    }
    if (args.debugDir) {
      const diagnostic = {
        url: currentUrl,
        title: await page.title().catch(() => ''),
        frames: await Promise.all(
          page.frames().map(async (frame) => ({
            url: frame.url(),
            inputs: await frame
              .locator('input')
              .evaluateAll((inputs) =>
                inputs.map((input) => ({
                  type: input.type,
                  name: input.name,
                  id: input.id,
                  placeholder: input.placeholder,
                })),
              )
              .catch(() => []),
            buttons: await frame
              .getByRole('button')
              .allTextContents()
              .catch(() => []),
            loginElements: await frame
              .locator('body *')
              .evaluateAll((elements) =>
                elements
                  .filter((element) => element.children.length === 0 && element.textContent?.trim() === '登录')
                  .map((element) => ({
                    tag: element.tagName,
                    className: element.className,
                    id: element.id,
                    parentTag: element.parentElement?.tagName || '',
                    parentClassName: element.parentElement?.className || '',
                  })),
              )
              .catch(() => []),
          })),
        ),
      };
      safeJsonWrite(path.join(args.debugDir, 'auth-diagnostic.json'), diagnostic);
      await page.screenshot({ path: path.join(args.debugDir, 'auth-screen.png'), fullPage: true }).catch(() => {});
    }
    await context.close();
    console.error(
      'ERROR: AGC authentication is still required after interactive login. Please confirm that login, MFA, or captcha completed successfully.',
    );
    process.exit(3);
  }

  for (const scope of [page, ...page.frames().filter((frame) => frame !== page.mainFrame())]) {
    const dismiss = scope.getByRole('button', { name: '知道了', exact: true });
    if ((await dismiss.count()) && (await dismiss.first().isVisible().catch(() => false))) {
      await dismiss.first().click({ timeout: 2500 }).catch(() => {});
      await page.waitForTimeout(500);
    }
  }

  try {
    await enterAgcTeamAndApp(page, args.url);
  } catch (error) {
    if (args.debugDir) {
      await page.screenshot({ path: path.join(args.debugDir, 'team-switch.png'), fullPage: true }).catch(() => {});
    }
    await context.close().catch(() => {});
    throw error;
  }
  captured.length = 0;
  requestVersionFilterApplied = false;

  // Best-effort: wait for the app to load and requests to happen.
  await page.waitForTimeout(6000);
  await navigateToCrashPage(page);

  let requestedVersionCode = '';
  for (const { json } of captured) {
    const code = json?.result?.queryConfig?.versionAndCode?.[args.version];
    if (code) {
      requestedVersionCode = String(code);
      break;
    }
  }
  const versionFilterSelected = await selectVersionFilter(page, args.version, requestedVersionCode);
  if (args.version) {
    console.log(
      `INFO: requested version ${args.version}; UI filter ${versionFilterSelected ? 'selected' : 'not found, validating response data'}`,
    );
  }
  if (args.debugDir) {
    await page
      .screenshot({ path: path.join(args.debugDir, 'version-filter.png'), fullPage: true })
      .catch(() => {});
    const filterDiagnostic = await Promise.all(
      page.frames().map(async (frame) => ({
        url: frame.url(),
        buttons: await frame
          .locator('button:visible')
          .allTextContents()
          .catch(() => []),
        versionLabels: await frame
          .getByText('应用版本', { exact: false })
          .evaluateAll((elements) => elements.map((element) => element.outerHTML))
          .catch(() => []),
        visibleInputs: await frame
          .locator('input:visible')
          .evaluateAll((inputs) =>
            inputs.map((input) => ({
              placeholder: input.placeholder,
              outerHTML: input.outerHTML,
            })),
          )
          .catch(() => []),
        visibleVersionNodes: await frame
          .getByText(args.version, { exact: true })
          .evaluateAll((elements) =>
            elements
              .filter((element) => {
                const style = window.getComputedStyle(element);
                return style.visibility !== 'hidden' && style.display !== 'none';
              })
              .map((element) => element.parentElement?.outerHTML || element.outerHTML),
          )
          .catch(() => []),
      })),
    );
    safeJsonWrite(path.join(args.debugDir, 'version-filter.json'), filterDiagnostic);
  }

  // Try to click "过去7天" if the UI shows a quick range picker.
  // Ignore failures (UI may differ).
  try {
    const quick = page.getByText('过去7天', { exact: true });
    if (await quick.count()) {
      await quick.first().click({ timeout: 2000 });
      await page.waitForTimeout(2500);
    }
  } catch (_) {}

  // If user passed days not 7, try a generic "过去X天" quick option.
  if (args.days !== 7) {
    try {
      const label = `过去${args.days}天`;
      const quick = page.getByText(label, { exact: true });
      if (await quick.count()) {
        await quick.first().click({ timeout: 2000 });
        await page.waitForTimeout(2500);
      }
    } catch (_) {}
  }

  if (args.summaryOnly) {
    if (args.version && !versionFilterSelected && !requestVersionFilterApplied) {
      console.error(`ERROR: cannot confirm AGC UI version filter for ${args.version}; refusing to report an aggregate rate.`);
      await context.close();
      process.exit(7);
    }
    const statisticsTab = page.getByText('统计', { exact: true });
    if (await statisticsTab.count()) {
      await statisticsTab.first().click({ timeout: 2500 }).catch(() => {});
      await page.waitForTimeout(3000);
    }

    const rate = await findCrashRate(page, captured);
    if (!rate) {
      console.error('ERROR: AGC-displayed crash rate was not found for the requested version and time range.');
      await context.close();
      process.exit(7);
    }

    const summary = {
      source: {
        url: args.url,
        days: args.days,
        fetchedAt: new Date().toISOString(),
      },
      version: args.version,
      crashRate: rate,
    };
    const summaryFile =
      args.outFile ||
      path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '.cache', `agc_crash_rate_${Date.now()}.json`);
    safeJsonWrite(summaryFile, summary);
    console.log(`OK: crash rate ${rate.display}; wrote summary to: ${summaryFile}`);
    await context.close();
    return;
  }

  // Try to switch to "问题" tab (issues list) if needed.
  try {
    const issueTab = page.getByText('问题', { exact: true });
    if (await issueTab.count()) {
      await issueTab.first().click({ timeout: 2000 });
      await page.waitForTimeout(2500);
    }
  } catch (_) {}

  for (const frame of page.frames()) {
    await frame
      .evaluate(() => {
        window.scrollTo({ top: document.documentElement.scrollHeight, behavior: 'instant' });
        for (const element of document.querySelectorAll('*')) {
          if (element.scrollHeight > element.clientHeight + 100) {
            element.scrollTop = element.scrollHeight;
          }
        }
      })
      .catch(() => {});
  }
  await page.waitForTimeout(4000);
  if (args.debugDir) {
    await page
      .screenshot({ path: path.join(args.debugDir, 'issue-list.png'), fullPage: true })
      .catch(() => {});
    const issueTables = await Promise.all(
      page.frames().map(async (frame) => ({
        url: frame.url(),
        headers: await frame
          .locator('table thead th')
          .allInnerTexts()
          .catch(() => []),
        rows: await frame
          .locator('table tbody tr')
          .allInnerTexts()
          .catch(() => []),
      })),
    );
    safeJsonWrite(path.join(args.debugDir, 'issue-table.json'), issueTables);
  }

  await flushCapturedResponses();

  // Heuristic: analyze only JSON responses captured by this live browser run.
  let best = null;
  let bestJson = null;
  for (const { record, json } of captured) {
    const scored = scoreIssueListCandidate(json);
    if (!scored) continue;
    const candidate = { ...scored, url: record.url };
    if (!best || candidate.score >= best.score) {
      best = candidate;
      bestJson = json;
    }
  }

  const result = {
    source: {
      url: args.url,
      days: args.days,
      top: args.top,
      fetchedAt: new Date().toISOString(),
      profileDir: args.profileDir,
      latestVersionOnly: args.latestVersionOnly,
      requestedVersion: args.version || null,
      runId,
      runStartedAt: new Date(runStartedAt).toISOString(),
      captureMode: 'live-playwright',
      browserCacheDisabled,
    },
    issues: [],
    debug: {
      bestCandidate: best,
      capturedCount: captured.length,
    },
  };

  if (best && bestJson) {
    const arr = getByPath(bestJson, best.keyPath);
    if (Array.isArray(arr)) {
      // Normalize fields as best as we can.
      const normalized = arr.map((x) => {
        const keys = Object.keys(x ?? {});
        const pick = (...names) => {
          for (const n of names) {
            for (const k of keys) {
              if (k.toLowerCase() === n.toLowerCase()) return x[k];
              if (k.includes(n)) return x[k];
            }
          }
          return undefined;
        };
        return {
          raw: x,
          id: pick('id', 'issueId', 'hash', 'key', 'issueKey', 'faultCharacteristic'),
          title: pick('title', 'name', 'issueName', 'problemName', '问题', '异常', 'faultStack'),
          crashCount: pick('crashCount', 'count', 'times', '次数', '崩溃次数', 'faultCount'),
          userCount: pick('userCount', 'users', 'affectedUsers', '影响用户', 'faultDeviceCount'),
          lastTime: pick('lastTime', 'lastDate', 'lastOccurred', '最近发生', 'lastSeen'),
          version: pick('version', 'versionName', 'ver', '应用版本', 'appVersionMax'),
          stack: undefined,
          stackCandidates: undefined,
        };
      });

      // Sort by crashCount desc if possible.
      normalized.sort((a, b) => {
        const an = Number(a.crashCount ?? 0);
        const bn = Number(b.crashCount ?? 0);
        return bn - an;
      });

      if (args.version) {
        result.debug.selectedVersion = args.version;
        const matchingVersion = normalized.filter((it) => String(it.version ?? '') === args.version);
        const allVersionsMissing = normalized.length > 0 && normalized.every((it) => !it.version);
        if (matchingVersion.length) {
          result.issues = matchingVersion.slice(0, args.top);
        } else if (allVersionsMissing && (versionFilterSelected || requestVersionFilterApplied)) {
          result.issues = normalized.slice(0, args.top).map((issue) => ({
            ...issue,
            version: args.version,
          }));
          result.debug.versionAssignedFromConfirmedFilter = true;
        } else if (normalized.length === 0) {
          result.debug.noIssuesForVersion = true;
          result.issues = [];
        } else {
          console.error(`ERROR: no crash issues found for official online version ${args.version}.`);
          await context.close();
          process.exit(4);
        }
      } else if (args.latestVersionOnly) {
        const versions = normalized
          .map((it) => ({
            vRaw: it.version,
            vParts: parseVersionParts(it.version),
          }))
          .filter((x) => x.vParts);

        let selected = null;
        for (const v of versions) {
          if (!selected || compareVersionParts(v.vParts, selected.vParts) > 0) selected = v;
        }

        if (selected) {
          const selectedStr = String(selected.vRaw);
          result.debug.selectedVersion = selectedStr;
          const filtered = normalized.filter((it) => String(it.version ?? '') === selectedStr);
          result.issues = filtered.slice(0, args.top);
        } else {
          result.debug.selectedVersion = null;
          result.debug.latestVersionNote = 'version field missing in captured responses';
          console.error('ERROR: cannot prove the latest online version because AGC response has no version field.');
          await context.close();
          process.exit(4);
        }
      } else {
        result.issues = normalized.slice(0, args.top);
      }
    }
  }

  if (!result.issues.length && !result.debug.noIssuesForVersion) {
    console.error('ERROR: Failed to extract issues list automatically.');
    console.error('Suggestions:');
    console.error(`- Re-run with --debug-dir to capture raw JSON responses, e.g.:`);
    console.error(`    node ${path.basename(process.argv[1])} --url "<url>" --days ${args.days} --top ${args.top} --debug-dir "/tmp/agc_debug"`);
    console.error(`- Verify AGC credentials/session and inspect captured responses.`);
    await context.close();
    process.exit(1);
  }

  if (args.withStacks) {
    // Try to open each issue and capture stack trace json responses.
    // When a processed directory is provided, continue by rank until the first
    // issue without a completed delivery marker has a stack.
    const stackIssueCount = args.processedDir ? result.issues.length : Math.min(result.issues.length, 1);
    for (let i = 0; i < stackIssueCount; i++) {
      const issue = result.issues[i];
      if (args.gitlabProject) {
        issue.sharedDelivery = await queryDeliveryState({
          project: args.gitlabProject,
          target: args.gitlabTarget,
          issue,
          gitRepo: args.gitRepo,
          onlineRef: args.onlineRef,
        });
        if (issue.sharedDelivery.skip) {
          issue.processed = true;
          issue.processedReason = issue.sharedDelivery.status;
          continue;
        }
      }
      const skippedMarker = loadSkippedMarker(args.skippedDir, issue);
      if (skippedMarker) {
        issue.processed = true;
        issue.processedReason = skippedMarker.record.skipType || 'skipped';
        issue.skipMarker = skippedMarker.path;
        issue.skipReason = skippedMarker.record.reason || '';
        continue;
      }
      const before = captured.length;
      const clicked = await bestEffortClickIssue(page, issue);
      if (!clicked) {
        console.error(`ERROR: cannot open crash issue detail: ${issue.title ?? issue.id ?? i}`);
        await context.close();
        process.exit(5);
      }

      await page.waitForTimeout(4500);
      await flushCapturedResponses();
      const detailFrameUrl = page
        .frames()
        .map((frame) => frame.url())
        .find(
          (url) =>
            /\/agc\/apm\/oas\/index\.html/i.test(url) &&
            !/#\/dfx-dashboard(?:$|[?&])/i.test(url),
        );
      if (detailFrameUrl) {
        issue.agcDetailUrl = detailFrameUrl;
      }
      const after = captured.slice(before);
      const stacks = [];
      for (const { json } of after) {
        stacks.push(...findLikelyStackStrings(json));
      }
      let stackSource = 'live-network-response';
      if (!stacks.length) {
        stacks.push(...(await findLikelyStacksInLivePage(page)));
        stackSource = 'live-page-dom';
      }
      if (stacks.length) {
        issue.stack = stacks[0];
        issue.stackCandidates = stacks.slice(0, 3);
        issue.stackSource = stackSource;
      } else {
        console.error(`ERROR: live AGC page did not expose a stack trace for: ${issue.title ?? issue.id ?? i}`);
        await context.close();
        process.exit(6);
      }

      // try to go back if a detail page was opened
      try {
        await page.goBack({ waitUntil: 'domcontentloaded', timeout: 2000 });
        await page.waitForTimeout(1200);
      } catch (_) {}

      if (args.processedDir) {
        issue.issueHash = issueHash(issue);
        issue.processed = !issue.sharedDelivery && Boolean(findCompletedMarker(args.processedDir, issue));
        if (!issue.processed) break;
      }
    }
  }

  const outFile =
    args.outFile ||
    path.join(os.tmpdir(), `agc_top_issues_${runId}.json`);
  safeJsonWrite(outFile, result);
  console.log(`OK: wrote ${result.issues.length} issues to: ${outFile}`);

  await context.close();
}

if (process.argv[1] && fs.realpathSync(path.resolve(process.argv[1])) === fs.realpathSync(fileURLToPath(import.meta.url))) {
  main().catch((e) => {
    console.error('FATAL:', e?.stack || e);
    process.exit(1);
  });
}

