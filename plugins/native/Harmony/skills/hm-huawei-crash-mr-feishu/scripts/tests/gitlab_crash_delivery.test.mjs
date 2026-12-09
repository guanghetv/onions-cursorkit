import assert from 'node:assert/strict';
import test from 'node:test';
import {
  classifyDeliveryState,
  gitlabGetAll,
  metadataComment,
} from '../gitlab_crash_delivery.mjs';

const issue = {
  id: 'issue-1',
  title: 'native crash',
  version: '7.112.0',
};

function mergedMr(observedVersion = '7.111.0') {
  return {
    iid: 1,
    state: 'merged',
    web_url: 'https://gitlab.example/mr/1',
    merge_commit_sha: 'merged-commit',
    description: metadataComment(issue.id, observedVersion),
  };
}

test('skips a merged fix observed on the current online version', () => {
  const result = classifyDeliveryState([mergedMr(issue.version)], issue);
  assert.equal(result.skip, true);
  assert.equal(result.status, 'merged_waiting_release');
});

test('skips an older-version fix merged into target but not online tag', () => {
  const result = classifyDeliveryState([mergedMr()], issue, {
    target: 'develop',
    onlineRef: 'refs/tags/TAG_V7.112.0',
    containsCommit: (commit, ref) =>
      commit === 'merged-commit' && ref === 'refs/remotes/origin/develop',
  });
  assert.equal(result.skip, true);
  assert.equal(result.detectedBy, 'merged-in-target-not-online');
});

test('matches a historical MR by its crash-fix source branch', () => {
  const mr = {
    ...mergedMr(),
    description: '',
    source_branch:
      'fix/huawei-crash/native-crash-5bab3b55ea',
  };
  const result = classifyDeliveryState([mr], issue, {
    target: 'develop',
    onlineRef: 'refs/tags/TAG_V7.112.0',
    containsCommit: (commit, ref) =>
      commit === 'merged-commit' && ref === 'refs/remotes/origin/develop',
  });
  assert.equal(result.skip, true);
  assert.equal(result.matchedBy, 'legacy-source-branch');
  assert.equal(result.detectedBy, 'merged-in-target-not-online');
});

test('reanalyzes when the merged fix is already in the online tag', () => {
  const result = classifyDeliveryState([mergedMr()], issue, {
    target: 'develop',
    onlineRef: 'refs/tags/TAG_V7.112.0',
    containsCommit: (commit, ref) =>
      commit === 'merged-commit' &&
      (ref === 'refs/remotes/origin/develop' || ref === 'refs/tags/TAG_V7.112.0'),
  });
  assert.equal(result.skip, false);
  assert.equal(result.status, 'unprocessed');
});

test('reanalyzes when the merged fix is not in the target branch', () => {
  const result = classifyDeliveryState([mergedMr()], issue, {
    target: 'develop',
    onlineRef: 'refs/tags/TAG_V7.112.0',
    containsCommit: () => false,
  });
  assert.equal(result.skip, false);
  assert.equal(result.status, 'unprocessed');
});

test('reads every GitLab pagination page', async () => {
  const requestedPages = [];
  const result = await gitlabGetAll(
    'https://gitlab.example/api/v4',
    'token',
    '/projects/1/merge_requests?per_page=100',
    async (url) => {
      const page = url.searchParams.get('page');
      requestedPages.push(page);
      return new Response(JSON.stringify([{ iid: Number(page) }]), {
        status: 200,
        headers: { 'x-next-page': page === '1' ? '2' : '' },
      });
    },
  );
  assert.deepEqual(requestedPages, ['1', '2']);
  assert.deepEqual(result.map((item) => item.iid), [1, 2]);
});
