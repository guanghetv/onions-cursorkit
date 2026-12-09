function stringify(value) {
  if (value == null) {
    return '';
  }
  if (typeof value === 'object') {
    return `\`${JSON.stringify(value)}\``;
  }
  return `\`${String(value)}\``;
}

function table(headers, rows) {
  return [
    `| ${headers.join(' | ')} |`,
    `| ${headers.map(() => '---').join(' | ')} |`,
    ...rows.map((row) => `| ${row.join(' | ')} |`),
  ].join('\n');
}

export function writeReport(result) {
  const problemRows = result.hits
    .filter((hit) => hit.status !== 'match' && hit.status !== 'not-applicable')
    .map((hit) => [
      stringify(hit.nodeId),
      stringify(hit.field),
      stringify(hit.figmaValue),
      stringify(hit.normalizedFigmaValue),
      stringify(hit.tokenName),
      stringify(hit.androidProperty),
      stringify(hit.status),
      hit.reason ?? '',
    ]);

  const hitRows = result.hits.map((hit) => [
    stringify(hit.nodeId),
    stringify(hit.field),
    stringify(hit.figmaValue),
    stringify(hit.normalizedFigmaValue),
    stringify(hit.figmaAndroidValue),
    stringify(hit.tokenName),
    stringify(hit.androidProperty),
    stringify(hit.tokenValue),
    stringify(hit.androidValue),
    stringify(hit.status),
    stringify(hit.matchedMode),
  ]);

  return `# Figma Android Token Match Report

## 1. Input

${table(
  ['Item', 'Value'],
  [
    ['Model', stringify(result.source.modelPath)],
    ['Tokens', stringify(result.source.tokensPath)],
  ],
)}

## 2. Summary

${table(
  ['Metric', 'Value'],
  [
    ['Total hits', stringify(result.summary.total)],
    ['Matched', stringify(result.summary.match)],
    ['Mismatched', stringify(result.summary.mismatch)],
    ['Missing token', stringify(result.summary.missingToken)],
    ['Not applicable', stringify(result.summary.notApplicable)],
    ['Unsupported', stringify(result.summary.unsupported)],
  ],
)}

## 3. Problems To Review

${problemRows.length > 0 ? table(['nodeId', 'field', 'Figma', 'Normalized Figma', 'Token', 'Android', 'status', 'reason'], problemRows) : 'No blocking token problems found.'}

## 4. All Token Hits

${table(
  [
    'nodeId',
    'field',
    'Figma',
    'Normalized Figma',
    'Figma Android',
    'Token',
    'Android property',
    'Token value',
    'Android value',
    'status',
    'matched mode',
  ],
  hitRows,
)}

## 5. Current Stage

This report only proves that normalized Figma size and basic visual fields were matched against global Android design tokens. It does not prove XML/Kotlin generation, component semantics, or visual correctness.
`;
}
