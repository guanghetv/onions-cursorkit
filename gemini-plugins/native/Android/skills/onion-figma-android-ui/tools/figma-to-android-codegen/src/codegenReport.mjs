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

export function writeCodegenReport({ ir, xmlFiles, composeFiles }) {
  const issueRows = ir.issues.map((issue) => [
    stringify(issue.nodeId),
    stringify(issue.field),
    stringify(issue.status),
    issue.reason ?? '',
  ]);
  const fileRows = [
    ...xmlFiles.map((file) => ['XML', stringify(file.path)]),
    ...composeFiles.map((file) => ['Compose', stringify(file.path)]),
  ];

  return `# Figma Android Codegen Report

## 1. Summary

${table(
  ['Metric', 'Value'],
  [
    ['Root nodes', stringify(ir.summary.rootNodeCount)],
    ['Total nodes', stringify(ir.summary.nodeCount)],
    ['Assets', stringify(ir.summary.assetCount)],
    ['Issues', stringify(ir.summary.blockingIssueCount)],
  ],
)}

## 2. Generated Files

${table(['Target', 'Path'], fileRows)}

## 3. Issues

${issueRows.length > 0 ? table(['nodeId', 'field', 'status', 'reason'], issueRows) : 'No token or unsupported-field issues found.'}

## 4. Boundary

This generator writes XML and Compose source from the same Android UI IR. The output still needs Android-side syntax checks and visual review before production use.
`;
}
