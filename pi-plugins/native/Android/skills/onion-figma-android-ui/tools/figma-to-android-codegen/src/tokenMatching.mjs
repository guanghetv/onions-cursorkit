import { matchSizeTokens } from '../../figma-to-android-token-matcher/src/sizeMatcher.mjs';
import { buildTokenIndex } from '../../figma-to-android-token-matcher/src/tokenUtils.mjs';
import { matchVisualTokens } from '../../figma-to-android-token-matcher/src/visualMatcher.mjs';

function summarize(hits) {
  return {
    total: hits.length,
    match: hits.filter((hit) => hit.status === 'match').length,
    mismatch: hits.filter((hit) => hit.status === 'mismatch').length,
    missingToken: hits.filter((hit) => hit.status === 'missing-token').length,
    notApplicable: hits.filter((hit) => hit.status === 'not-applicable').length,
    unsupported: hits.filter((hit) => hit.status === 'unsupported').length,
  };
}

export function matchTokensForCodegen(model, tokens, source = {}) {
  const index = buildTokenIndex(tokens);
  const hits = [...matchSizeTokens(model, index), ...matchVisualTokens(model, index)];

  return {
    schemaVersion: 1,
    source,
    modelSource: model.source,
    hits,
    summary: summarize(hits),
  };
}
