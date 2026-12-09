#!/usr/bin/env node

import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import {
  loadRegistry,
  resolveRepositories,
  validateRegistry,
} from '../har_registry.mjs';
import { findConflicts, pathsOverlap } from '../gitlab_check_module_mrs.mjs';
import {
  findAppDependencies,
  nextFormalVersion,
  readPackageVersion,
  replaceDependency,
  replacePackageVersion,
  resolveAppDependency,
} from '../har_version.mjs';
import {
  issueHash,
  legacyIssueHash,
  loadSkippedMarker,
  selectFirstUnprocessedIssue,
  writeSkippedMarker,
} from '../select_unprocessed_issue.mjs';
import { cleanupCrashWorktrees } from '../cleanup_crash_worktrees.mjs';
import { validateCrashReport } from '../validate_crash_report.mjs';
import { scoreIssueListCandidate } from '../agc_fetch_top_issues.mjs';
import {
  classifyDeliveryState,
  metadataComment,
  parseMetadata,
} from '../gitlab_crash_delivery.mjs';

const TEST_DIR = path.dirname(fileURLToPath(import.meta.url));
const fixture = path.join(TEST_DIR, 'fixtures', 'har-repositories.valid.json');
const scriptsDir = path.join(TEST_DIR, '..');

for (const scriptName of ['deliver_crash_fix.sh', 'deliver_cross_repo_fix.sh']) {
  const script = fs.readFileSync(path.join(scriptsDir, scriptName), 'utf8');
  assert.match(
    script,
    /trap 'status=\$\?; cleanup; agc_skill_blocked_on_exit "\$\{status\}"' EXIT/,
    `${scriptName} must keep the cleanup EXIT trap`,
  );
}
assert.match(
  fs.readFileSync(path.join(scriptsDir, 'prepare_crash_fix.sh'), 'utf8'),
  /FEISHU_NO_CRASH_NOTIFICATION=sent/,
);
assert.match(
  fs.readFileSync(path.join(scriptsDir, 'notify_crash_workflow.sh'), 'utf8'),
  /"already-fixed": "【鸿蒙线上崩溃检查完成：develop 已包含修复】"/,
);
const blockedTrap = fs.readFileSync(path.join(scriptsDir, 'trap_skill_blocked.sh'), 'utf8');
assert.match(blockedTrap, /A non-zero exit does not send Feishu/);
assert.doesNotMatch(blockedTrap, /notify_skill_blocked\.sh/);
const workflowNotify = fs.readFileSync(path.join(scriptsDir, 'notify_crash_workflow.sh'), 'utf8');
assert.match(workflowNotify, /agc_crash_skip_notes\.txt/);
assert.match(workflowNotify, /record_skip/);
const verifyScript = fs.readFileSync(path.join(scriptsDir, 'verify_har_integration.sh'), 'utf8');
assert.doesNotMatch(verifyScript, /notify_failure/);
const prepareScript = fs.readFileSync(path.join(scriptsDir, 'prepare_crash_fix.sh'), 'utf8');
assert.match(prepareScript, /discard_unpushed_fix_checkout/);

const registry = loadRegistry(fixture);
assert.equal(registry.repositories.length, 1);
assert.equal('appDependencyFiles' in registry.repositories[0], false);
assert.equal(resolveRepositories(registry, { packageName: '@yangcong/sample' }).length, 1);
assert.equal(
  resolveRepositories(registry, { text: 'at oh_modules/@yangcong/sample/src/main/Index.ets' }).length,
  1,
);
assert.deepEqual(validateRegistry({ schemaVersion: 1, repositories: [] }), []);
assert.ok(validateRegistry({ schemaVersion: 2, repositories: [] }).length > 0);
const absoluteRepoPathRegistry = structuredClone(registry);
absoluteRepoPathRegistry.repositories[0].localRepoPath = '/Users/example/sample';
assert.ok(validateRegistry(absoluteRepoPathRegistry).some((error) => error.includes('localRepoPath')));
const nestedRepoPathRegistry = structuredClone(registry);
nestedRepoPathRegistry.repositories[0].localRepoPath = '../group/sample';
assert.ok(validateRegistry(nestedRepoPathRegistry).some((error) => error.includes('localRepoPath')));
const externalHarRegistry = structuredClone(registry);
externalHarRegistry.repositories[0].packages = ['@vendor/sample'];
assert.ok(
  validateRegistry(externalHarRegistry).some(
    (error) => error.includes('@yangcong') && error.includes('@vendor/sample'),
  ),
);

assert.equal(nextFormalVersion('2.4.5'), '2.5.0');
assert.equal(nextFormalVersion('2.4.0'), '2.5.0');
assert.equal(nextFormalVersion('2.4.11', true), '3.0.0');
assert.equal(
  scoreIssueListCandidate({ result: { crashCluster: { list: [] } } })?.keyPath,
  'result.crashCluster.list',
);

const crashIssue = { id: 'issue-1', title: 'Native crash', version: '7.2.0' };
assert.equal(
  issueHash({ ...crashIssue, stack: 'stack-a' }),
  issueHash({ ...crashIssue, title: '标题变化', stack: 'stack-b' }),
);
assert.notEqual(
  legacyIssueHash({ ...crashIssue, stack: 'stack-a' }),
  legacyIssueHash({ ...crashIssue, stack: 'stack-b' }),
);
const metadata = metadataComment(crashIssue.id, crashIssue.version);
assert.deepEqual(parseMetadata(metadata), {
  issueId: crashIssue.id,
  observedVersion: crashIssue.version,
});
assert.equal(
  classifyDeliveryState(
    [{ iid: 1, state: 'opened', web_url: 'https://example/mr/1', description: metadata }],
    crashIssue,
  ).status,
  'in_progress',
);
assert.equal(
  classifyDeliveryState(
    [{ iid: 2, state: 'merged', web_url: 'https://example/mr/2', description: metadata }],
    crashIssue,
  ).status,
  'merged_waiting_release',
);
assert.equal(
  classifyDeliveryState(
    [{
      iid: 3,
      state: 'merged',
      web_url: 'https://example/mr/3',
      description: metadataComment(crashIssue.id, '7.1.0'),
    }],
    crashIssue,
  ).skip,
  false,
);
assert.equal(
  classifyDeliveryState(
    [{
      iid: 4,
      state: 'merged',
      web_url: 'https://example/mr/4',
      description: `问题：${crashIssue.title}\n影响版本：${crashIssue.version}`,
    }],
    crashIssue,
  ).matchedBy,
  'legacy-description',
);

assert.equal(pathsOverlap('features/player/src/A.ets', 'features/player'), true);
assert.equal(pathsOverlap('features/login/src/A.ets', 'features/player'), false);
const conflicts = findConflicts(
  [
    {
      iid: 1,
      changes: [{ old_path: 'features/player/src/A.ets', new_path: 'features/player/src/A.ets' }],
    },
    {
      iid: 2,
      changes: [{ old_path: 'features/login/src/A.ets', new_path: 'features/login/src/A.ets' }],
    },
  ],
  ['features/player'],
);
assert.deepEqual(conflicts.map((item) => item.iid), [1]);
assert.deepEqual(
  findConflicts([{ iid: 3, overflow: true, changes: [] }], ['features/player']).map(
    (item) => item.iid,
  ),
  [3],
);

const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'har-workflow-test-'));
try {
  const packageFile = path.join(temp, 'oh-package.json5');
  fs.writeFileSync(
    packageFile,
    '{\n  "name": "fixture",\n  "version": "2.4.5",\n  "dependencies": {\n    "@yangcong/sample": "2.4.0"\n  }\n}\n',
  );
  assert.equal(readPackageVersion(packageFile), '2.4.5');
  replacePackageVersion(packageFile, '2.5.0');
  assert.equal(readPackageVersion(packageFile), '2.5.0');
  const dependencies = findAppDependencies(temp, '@yangcong/sample');
  assert.equal(dependencies.length, 1);
  assert.equal(dependencies[0].file, 'oh-package.json5');
  assert.equal(dependencies[0].version, '2.4.0');
  replaceDependency(packageFile, '@yangcong/sample', 'file:/tmp/sample.har');
  assert.equal(
    findAppDependencies(temp, '@yangcong/sample')[0].version,
    'file:/tmp/sample.har',
  );
  replaceDependency(packageFile, '@yangcong/sample', '2.4.0');
  const moduleDir = path.join(temp, 'features', 'sample');
  fs.mkdirSync(moduleDir, { recursive: true });
  fs.writeFileSync(
    path.join(moduleDir, 'oh-package.json5'),
    '{\n  "dependencies": { "@yangcong/sample": "2.4.0" }\n}\n',
  );
  assert.deepEqual(
    [...new Set(findAppDependencies(temp, '@yangcong/sample').map((item) => item.file))].sort(),
    ['features/sample/oh-package.json5', 'oh-package.json5'],
  );
  assert.equal(resolveAppDependency(temp, '@yangcong/sample').version, '2.4.0');
  replaceDependency(
    path.join(moduleDir, 'oh-package.json5'),
    '@yangcong/sample',
    '2.3.0',
  );
  assert.throws(
    () => resolveAppDependency(temp, '@yangcong/sample'),
    /inconsistent app dependency versions/,
  );
  replaceDependency(
    path.join(moduleDir, 'oh-package.json5'),
    '@yangcong/sample',
    '2.4.0',
  );

  const nestedVersionFile = path.join(temp, 'nested-oh-package.json5');
  fs.writeFileSync(
    nestedVersionFile,
    '{\n  "metadata": { "version": "9.9.9" },\n  "version": "3.1.7"\n}\n',
  );
  assert.equal(readPackageVersion(nestedVersionFile), '3.1.7');
  replacePackageVersion(nestedVersionFile, '3.2.0');
  assert.equal(readPackageVersion(nestedVersionFile), '3.2.0');
  assert.match(fs.readFileSync(nestedVersionFile, 'utf8'), /"metadata": \{ "version": "9\.9\.9" \}/);

  const processedDir = path.join(temp, 'processed');
  fs.mkdirSync(processedDir);
  const issues = [
    { id: 'top1', title: 'Top 1', version: '7.1.0', stack: 'stack-1' },
    { id: 'top2', title: 'Top 2', version: '7.1.0', stack: 'stack-2' },
  ];
  assert.equal(selectFirstUnprocessedIssue({ issues: [] }, processedDir).status, 'no_issues');
  assert.equal(selectFirstUnprocessedIssue({ issues }, processedDir).rank, 1);
  fs.writeFileSync(path.join(processedDir, `${issueHash(issues[0])}.mr-url`), 'https://example/mr/1');
  const selectedTop2 = selectFirstUnprocessedIssue({ issues }, processedDir);
  assert.equal(selectedTop2.status, 'selected');
  assert.equal(selectedTop2.rank, 2);
  assert.deepEqual(selectedTop2.skipped.map((item) => item.rank), [1]);
  const selectedDespiteLocalMarker = selectFirstUnprocessedIssue({
    issues: [{
      ...issues[0],
      sharedDelivery: { skip: false, status: 'unprocessed' },
    }],
  }, processedDir);
  assert.equal(selectedDespiteLocalMarker.status, 'selected');
  fs.writeFileSync(path.join(processedDir, `${issueHash(issues[1])}.partial.json`), '{}');
  assert.equal(selectFirstUnprocessedIssue({ issues }, processedDir).rank, 2);
  fs.writeFileSync(path.join(processedDir, `${issueHash(issues[1])}.json`), '{}');
  assert.equal(selectFirstUnprocessedIssue({ issues }, processedDir).status, 'all_processed');
  assert.equal(
    selectFirstUnprocessedIssue({ issues: [issues[0], { ...issues[1], stack: '' }] }, processedDir)
      .status,
    'missing_stack',
  );
  const sharedProcessed = {
    ...issues[0],
    stack: undefined,
    processed: true,
    processedReason: 'merged_waiting_release',
    sharedDelivery: { mrUrl: 'https://example/mr/5' },
  };
  const selectedAfterShared = selectFirstUnprocessedIssue(
    { issues: [sharedProcessed, issues[1]] },
    path.join(temp, 'empty-processed'),
  );
  assert.equal(selectedAfterShared.rank, 2);
  assert.equal(selectedAfterShared.skipped[0].reason, 'merged_waiting_release');

  const skippedDir = path.join(temp, 'skipped');
  const systemIssue = {
    id: 'system-top1',
    title: '/system/lib64/libutils.z.so',
    version: '7.1.0',
  };
  const skipMarker = writeSkippedMarker(
    skippedDir,
    systemIssue,
    'system-issue',
    '调用栈全部位于系统库',
  );
  assert.equal(loadSkippedMarker(skippedDir, systemIssue)?.path, skipMarker);
  assert.equal(
    loadSkippedMarker(skippedDir, { ...systemIssue, title: '标题展示发生变化' })?.path,
    skipMarker,
  );
  const emptyProcessedDir = path.join(temp, 'empty-processed-for-skip');
  const selectedAfterSystemIssue = selectFirstUnprocessedIssue(
    { issues: [systemIssue, issues[1]] },
    emptyProcessedDir,
    skippedDir,
  );
  assert.equal(selectedAfterSystemIssue.rank, 2);
  assert.equal(selectedAfterSystemIssue.skipped[0].reason, 'system-issue');
  assert.equal(
    loadSkippedMarker(skippedDir, { ...systemIssue, version: '7.2.0' }),
    null,
  );

  const now = Date.now();
  const validReport = {
    source: {
      runId: 'run-1',
      captureMode: 'live-playwright',
      browserCacheDisabled: true,
      requestedVersion: '7.1.0',
      days: 7,
      top: 5,
      runStartedAt: new Date(now - 1000).toISOString(),
      fetchedAt: new Date(now).toISOString(),
    },
    issues: [{ stack: 'stack', stackSource: 'live-network-response' }],
  };
  assert.deepEqual(validateCrashReport(validReport, {
    version: '7.1.0',
    minimumEpoch: Math.floor((now - 2000) / 1000),
  }), []);
  assert.ok(validateCrashReport({
    ...validReport,
    source: { ...validReport.source, browserCacheDisabled: false },
  }, {
    version: '7.1.0',
    minimumEpoch: Math.floor((now - 2000) / 1000),
  }).some((error) => error.includes('browserCacheDisabled')));

  const repoRoot = path.join(temp, 'cleanup-repo');
  const onlineWorktree = path.join(temp, 'cleanup-online');
  fs.mkdirSync(repoRoot);
  execFileSync('git', ['init', '-q'], { cwd: repoRoot });
  execFileSync('git', ['config', 'user.email', 'test@example.com'], { cwd: repoRoot });
  execFileSync('git', ['config', 'user.name', 'Test'], { cwd: repoRoot });
  fs.writeFileSync(path.join(repoRoot, 'file.txt'), 'content');
  execFileSync('git', ['add', 'file.txt'], { cwd: repoRoot });
  execFileSync('git', ['commit', '-q', '-m', 'init'], { cwd: repoRoot });
  execFileSync('git', ['worktree', 'add', '--detach', onlineWorktree, 'HEAD'], { cwd: repoRoot });
  const cleanupResults = cleanupCrashWorktrees({
    onlineSourceRoot: onlineWorktree,
    repositories: [{ type: 'app', repoRoot, worktree: repoRoot }],
  });
  assert.equal(cleanupResults.find((item) => item.kind === 'online-source')?.status, 'removed');
  assert.equal(fs.existsSync(onlineWorktree), false);

  const deliveryRemote = path.join(temp, 'delivery-remote.git');
  const deliveryRepo = path.join(temp, 'delivery-repo');
  const deliveryHome = path.join(temp, 'delivery-home');
  const mockBin = path.join(temp, 'mock-bin');
  fs.mkdirSync(deliveryHome);
  fs.mkdirSync(mockBin);
  execFileSync('git', ['init', '--bare', '-q', deliveryRemote]);
  fs.mkdirSync(deliveryRepo);
  execFileSync('git', ['init', '-q'], { cwd: deliveryRepo });
  execFileSync('git', ['config', 'user.email', 'test@example.com'], { cwd: deliveryRepo });
  execFileSync('git', ['config', 'user.name', 'Test'], { cwd: deliveryRepo });
  fs.writeFileSync(path.join(deliveryRepo, 'source.txt'), 'before');
  execFileSync('git', ['add', 'source.txt'], { cwd: deliveryRepo });
  execFileSync('git', ['commit', '-q', '-m', 'init'], { cwd: deliveryRepo });
  execFileSync('git', ['branch', '-M', 'develop'], { cwd: deliveryRepo });
  execFileSync('git', ['remote', 'add', 'origin', deliveryRemote], { cwd: deliveryRepo });
  execFileSync('git', ['push', '-q', '-u', 'origin', 'develop'], { cwd: deliveryRepo });
  execFileSync('git', ['checkout', '-q', '-b', 'fix/huawei-crash/delivery-test'], { cwd: deliveryRepo });
  fs.writeFileSync(path.join(deliveryRepo, 'source.txt'), 'after');

  const glabMock = path.join(mockBin, 'glab');
  fs.writeFileSync(glabMock, '#!/usr/bin/env bash\nexit 1\n');
  fs.chmodSync(glabMock, 0o755);
  const curlMock = path.join(mockBin, 'curl');
  const curlCounter = path.join(temp, 'curl-counter');
  fs.writeFileSync(curlMock, `#!/usr/bin/env bash
out=""
while [[ $# -gt 0 ]]; do
  if [[ "$1" == "-o" ]]; then out="$2"; shift 2; else shift; fi
done
count=0
[[ -f "${curlCounter}" ]] && count="$(cat "${curlCounter}")"
count=$((count + 1))
printf '%s' "$count" > "${curlCounter}"
if [[ "$count" -lt 3 ]]; then exit 1; fi
printf '%s' '{"StatusCode":0,"code":0}' > "$out"
printf '200'
`);
  fs.chmodSync(curlMock, 0o755);
  const sleepMock = path.join(mockBin, 'sleep');
  fs.writeFileSync(sleepMock, '#!/usr/bin/env bash\nexit 0\n');
  fs.chmodSync(sleepMock, 0o755);

  const deliveryContext = path.join(temp, 'delivery-context.json');
  const deliveryDescription = path.join(temp, 'delivery-description.md');
  fs.writeFileSync(deliveryContext, JSON.stringify({
    issueHash: 'delivery-test',
    issueId: 'issue-delivery-test',
    issueTitle: 'Delivery test',
    agcDetailUrl: 'https://example.com/agc',
    version: '7.1.0',
    crashCount: 1,
    branch: 'fix/huawei-crash/delivery-test',
    targetBranch: 'develop',
    worktree: deliveryRepo,
  }));
  fs.writeFileSync(deliveryDescription, '测试 MR 描述');
  assert.throws(() => execFileSync(
    path.join(TEST_DIR, '..', 'deliver_crash_fix.sh'),
    [deliveryContext, deliveryDescription],
    {
      env: {
        ...process.env,
        PATH: `${mockBin}:${process.env.PATH}`,
        HOME: deliveryHome,
        AGC_VERIFY_COMMAND: 'true',
        FEISHU_WEBHOOK_URL: 'https://example.invalid/webhook',
      },
      stdio: 'pipe',
    },
  ));
  const partial = JSON.parse(fs.readFileSync(path.join(
    deliveryHome,
    'Library/Application Support/YCMathHarmony/agc-attempts/delivery-test.partial.json',
  ), 'utf8'));
  assert.equal(partial.failedStage, 'create_app_mr');
  assert.equal(partial.mrResults[0].status, 'pushed');
  assert.equal(fs.readFileSync(curlCounter, 'utf8'), '3');
} finally {
  fs.rmSync(temp, { recursive: true, force: true });
}

console.log('HAR workflow tests passed');
