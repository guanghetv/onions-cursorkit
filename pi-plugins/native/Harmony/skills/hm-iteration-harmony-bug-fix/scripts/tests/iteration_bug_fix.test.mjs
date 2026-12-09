import test from 'node:test';
import assert from 'node:assert/strict';
import {
  classifyCandidate,
  selectCandidate,
  transitionTarget,
} from '../meegle_bug_workflow.mjs';
import {
  branchCandidates,
  classifyBugState,
  metadataComment,
} from '../gitlab_bug_state.mjs';
import { nextTestVersion } from '../har_test_version.mjs';
import { buildCardContent, buildPayload } from '../notify_iteration_bug.mjs';

function item(id, title, status, platform, extra = {}) {
  return {
    work_item_id: id,
    name: title,
    status: { state_name: status },
    fields: [
      { field_name: 'BUG端分类', field_value: { label: platform } },
      { field_name: '规划迭代', field_value: { label: 'Sprint114' } },
    ],
    ...extra,
  };
}

test('按视图顺序选择第一个有效鸿蒙 BUG，并记录字段不一致项', () => {
  const payload = {
    data: {
      list: [
        item('1', '【H】分类错误', '待修复', 'Android'),
        item('2', '【A】非鸿蒙', '待修复', 'Android'),
        item('3', '【H】首个有效问题', '重新打开', '鸿蒙HarmonyOS'),
        item('4', '【H】第二个有效问题', '修复中', '鸿蒙HarmonyOS'),
      ],
    },
  };
  const result = selectCandidate(payload, { projectKey: 'ycapp' });
  assert.equal(result.selected.id, '3');
  assert.equal(result.mismatches.length, 1);
  assert.equal(result.mismatches[0].id, '1');
});

test('只在标题和端分类同时符合时允许修复', () => {
  assert.deepEqual(
    classifyCandidate({
      title: ' 【H】问题',
      status: '待修复',
      platform: '鸿蒙HarmonyOS',
    }),
    {
      statusAllowed: true,
      titleHarmony: true,
      platformHarmony: true,
      mismatch: false,
      eligible: true,
    },
  );
  assert.equal(
    classifyCandidate({
      title: '【H】问题',
      status: '已关闭',
      platform: '鸿蒙HarmonyOS',
    }).eligible,
    false,
  );
});

test('HAR 测试版本只递增第三位且保持非零', () => {
  assert.equal(nextTestVersion('2.4.0'), '2.4.1');
  assert.equal(nextTestVersion('2.4.7'), '2.4.8');
  assert.throws(() => nextTestVersion('2.4'), /invalid three-part/);
});

test('已修复状态兼容项目工作流中的已解决名称', () => {
  const payload = {
    transition: [
      { id: 1, state_name: '待修复' },
      { id: 2, state_name: '已解决' },
    ],
  };
  assert.deepEqual(transitionTarget(payload, '已修复'), [{ id: '2', name: '已解决' }]);
});

test('MR 隐藏元数据用于识别进行中和已合并修复', () => {
  const description = metadataComment('ycapp', '123', 'feat/7.114.0/task');
  const opened = classifyBugState(
    [{ state: 'opened', description, web_url: 'https://gitlab.example/mr/1' }],
    { projectKey: 'ycapp', bugId: '123', targetBranch: 'feat/7.114.0/task' },
  );
  assert.equal(opened.status, 'in_progress');
  assert.equal(opened.skip, true);
  const merged = classifyBugState(
    [{ state: 'merged', description, merge_commit_sha: 'abc' }],
    { projectKey: 'ycapp', bugId: '123', targetBranch: 'feat/7.114.0/task' },
  );
  assert.equal(merged.status, 'merged');
});

test('关联分支候选可从显式字段和 BUG 原始内容提取', () => {
  const candidates = branchCandidates({
    selected: {
      branch: 'feat/7.114.0/task',
      raw: { comment: 'HAR 开发分支 dev_network_114，请勿使用 develop' },
    },
  });
  assert.deepEqual(candidates.sort(), ['dev_network_114', 'feat/7.114.0/task']);
  assert.deepEqual(branchCandidates({ selected: { raw: { comment: '没有填写分支' } } }), []);
  assert.deepEqual(
    branchCandidates({ selected: { branch: 'fix/Sprint114/123-bug' } }),
    [],
  );
});

test('飞书消息中的链接全部使用文案超链接', () => {
  const context = {
    selected: {
      id: '123',
      title: '【H】测试问题',
      bugUrl: 'https://project.feishu.cn/ycapp/detail/123',
      urls: [
        'https://project.feishu.cn/ycapp/detail/123',
        'https://project.feishu.cn/ycapp/detail/456',
      ],
    },
    delivery: {
      mrResults: [
        {
          type: 'app',
          mrUrl: 'https://gitlab.example/app/-/merge_requests/1',
        },
      ],
    },
  };
  const content = buildCardContent('completed', context);
  assert.match(content, /\[查看 BUG\]\(https:\/\/project\.feishu\.cn/);
  assert.match(content, /\[查看关联需求\]\(https:\/\/project\.feishu\.cn/);
  assert.match(content, /\[查看主工程 MR\]\(https:\/\/gitlab\.example/);
  const withoutMarkdownLinks = content.replace(/\[[^\]]+\]\(https?:\/\/[^)]+\)/g, '');
  assert.doesNotMatch(withoutMarkdownLinks, /https?:\/\//);
  assert.equal(buildPayload('completed', context).msg_type, 'interactive');
});

test('字段不一致通知不裸露 BUG 长链接', () => {
  const context = {
    mismatches: [
      {
        id: '1',
        title: '【H】分类错误',
        platform: 'Android',
        bugUrl: 'https://project.feishu.cn/ycapp/detail/1',
        classification: { titleHarmony: true, platformHarmony: false },
      },
    ],
  };
  const content = buildCardContent('field-mismatch', context);
  assert.match(content, /\[查看字段不一致 BUG\]\(https:\/\/project\.feishu\.cn/);
  assert.doesNotMatch(
    content.replace(/\[[^\]]+\]\(https?:\/\/[^)]+\)/g, ''),
    /https?:\/\//,
  );
});

test('部分交付失败通知保留已成功 MR 的命名链接', () => {
  const context = {
    selected: {
      id: '123',
      title: '【H】跨仓问题',
      bugUrl: 'https://project.feishu.cn/ycapp/detail/123',
    },
    delivery: {
      status: 'partial_failed',
      mrResults: [
        {
          type: 'har',
          status: 'created',
          mrUrl: 'https://gitlab.example/har/-/merge_requests/8',
        },
        { type: 'app', status: 'pushed', mrUrl: '' },
      ],
    },
  };
  const content = buildCardContent('partial-failure', context, {
    reason: '主工程 MR 创建失败',
  });
  assert.match(content, /主工程 MR 创建失败/);
  assert.match(content, /\[查看 HAR MR\]\(https:\/\/gitlab\.example/);
  assert.doesNotMatch(
    content.replace(/\[[^\]]+\]\(https?:\/\/[^)]+\)/g, ''),
    /https?:\/\//,
  );
});
