function flattenNodes(nodes) {
  return nodes.flatMap((node) => [node, ...flattenNodes(node.children ?? [])]);
}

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
  const header = `| ${headers.join(' | ')} |`;
  const divider = `| ${headers.map(() => '---').join(' | ')} |`;
  const body = rows.map((row) => `| ${row.join(' | ')} |`).join('\n');
  return [header, divider, body].filter(Boolean).join('\n');
}

function sourceSection(model) {
  const source = model.source;
  return table(
    ['Item', 'Value'],
    [
      ['Figma URL', source.url ? `<${source.url}>` : ''],
      ['fileKey', stringify(source.fileKey)],
      ['nodeId', stringify(source.nodeId)],
      ['Figma file', stringify(source.figmaFileName)],
      ['Density policy', stringify(source.densityPolicy)],
      ['Target', stringify(source.target)],
      ['Input path', stringify(source.inputPath)],
    ],
  );
}

function nodesSection(nodes) {
  return table(
    ['nodeId', 'name', 'type', 'role', 'parentId', 'componentSet', 'variant'],
    nodes.map((node) => [
      stringify(node.id),
      stringify(node.name),
      stringify(node.type),
      stringify(node.role),
      stringify(node.parentId),
      stringify(node.componentSetName),
      stringify(node.variant),
    ]),
  );
}

function fieldsSection(nodes) {
  return table(
    ['nodeId', 'layout', 'text', 'fills', 'radius'],
    nodes.map((node) => [
      stringify(node.id),
      stringify({
        ref: node.layout.ref,
        mode: node.layout.mode,
        height: node.layout.height,
        padding: node.layout.padding,
        gap: node.layout.gap,
      }),
      stringify({
        characters: node.text.characters,
        styleRef: node.text.styleRef,
        fontFamily: node.text.fontFamily,
        fontWeight: node.text.fontWeight,
        fontSize: node.text.fontSize,
      }),
      stringify({
        ref: node.visual.fillsRef,
        fills: node.visual.fills,
      }),
      stringify(node.visual.borderRadius),
    ]),
  );
}

function refsSection(fieldRefs) {
  return table(
    ['nodeId', 'field', 'ref', 'status'],
    fieldRefs.map((entry) => [
      stringify(entry.nodeId),
      stringify(entry.field),
      stringify(entry.ref),
      stringify(entry.status),
    ]),
  );
}

function unknownFieldsSection(unknownFields) {
  if (unknownFields.length === 0) {
    return 'No unknown fields.';
  }

  return table(
    ['nodeId', 'field', 'value'],
    unknownFields.map((entry) => [
      stringify(entry.nodeId),
      stringify(entry.field),
      stringify(entry.value),
    ]),
  );
}

export function writeAudit(model) {
  const nodes = flattenNodes(model.nodes);

  return `# Figma Android Audit

## 1. Input

${sourceSection(model)}

## 2. Element Inventory

${nodesSection(nodes)}

## 3. Extracted Fields

${fieldsSection(nodes)}

## 4. Expanded References

${refsSection(model.audit.fieldRefs)}

## 5. Unknown Fields

${unknownFieldsSection(model.audit.unknownFields)}

## 6. Current Stage

This audit is produced by the Figma MCP normalizer. It only proves that the saved MCP output was normalized into a structured model.

It does not prove token matching, Android code generation, or visual parity.
`;
}
