function flattenNodes(nodes) {
  return nodes.flatMap((node) => [node, ...flattenNodes(node.children ?? [])]);
}

function findButton(model) {
  return flattenNodes(model.nodes ?? []).find((node) => node.componentSetName === '圆形按钮');
}

function findTextNode(button) {
  return flattenNodes(button?.children ?? []).find((node) => node.role === 'text');
}

function hitByField(hits, field) {
  return hits.find((hit) => hit.field === field);
}

function matchedHit(hits, field) {
  const hit = hitByField(hits, field);
  return hit?.status === 'match' ? hit : null;
}

function skippedHits(hits) {
  return hits.filter((hit) => hit.status === 'mismatch' || hit.status === 'missing-token');
}

function escapeXml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/"/g, '&quot;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

function literalDp(value) {
  return value == null ? 'wrap_content' : `${value}dp`;
}

function literalSp(value) {
  return value == null ? '14sp' : `${value}sp`;
}

export function generateButtonOutputs(model, tokenResult) {
  const button = findButton(model);
  if (!button) {
    throw new Error('No 圆形按钮 component found in normalized model.');
  }

  const textNode = findTextNode(button);
  const hits = tokenResult.hits ?? [];
  const height = matchedHit(hits, 'layout.height');
  const paddingX = matchedHit(hits, 'layout.padding.horizontal');
  const fontSize = matchedHit(hits, 'text.fontSize');
  const background = matchedHit(hits, 'visual.fills.background');
  const textColor = matchedHit(hits, 'text.visual.fills');
  const radius = matchedHit(hits, 'visual.borderRadius');
  const skipped = skippedHits(hits);

  const xml = generateXml({
    text: textNode?.text?.characters ?? button.name,
    heightDp: height?.figmaAndroidValue,
    textSizeSp: fontSize?.figmaAndroidValue,
    textColor: textColor?.figmaValue,
  });

  const kotlin = generateKotlin({
    height,
    paddingX,
    fontSize,
    background,
    textColor,
    radius,
    skipped,
  });

  const report = generateReport({
    button,
    textNode,
    hits,
    skipped,
  });

  return {
    xml,
    kotlin,
    report,
    summary: {
      component: button.componentSetName,
      nodeId: button.id,
      generatedFields: [height, paddingX, fontSize, background, textColor, radius].filter(Boolean).length,
      skippedFields: skipped.length,
    },
  };
}

function generateXml({ text, heightDp, textSizeSp, textColor }) {
  return `<com.yangcong345.defaulttext.DefaultButton
    android:id="@+id/btnAction"
    android:layout_width="wrap_content"
    android:layout_height="${literalDp(heightDp)}"
    android:gravity="center"
    android:text="${escapeXml(text)}"
    android:textColor="${escapeXml(textColor ?? '#000000')}"
    android:textSize="${literalSp(textSizeSp)}" />
`;
}

function generateKotlin({ height, paddingX, fontSize, background, textColor, radius, skipped }) {
  const lines = [
    'private fun applyFigmaButtonTokens() {',
    '    // Generated snippet. Review before copying into an Activity/Fragment.',
  ];

  if (height) {
    lines.push(`    binding.btnAction.customHeight = ${height.androidProperty}`);
  }

  if (fontSize) {
    lines.push(`    binding.btnAction.textSize = ${fontSize.androidProperty}`);
  }

  if (paddingX) {
    lines.push('    binding.btnAction.setPadding(');
    lines.push(`        ${paddingX.androidProperty}.toPx().toInt(),`);
    lines.push('        0,');
    lines.push(`        ${paddingX.androidProperty}.toPx().toInt(),`);
    lines.push('        0');
    lines.push('    )');
  }

  if (textColor) {
    lines.push(`    binding.btnAction.setTextColor(${textColor.androidProperty}.toColorInt())`);
  }

  if (background || radius) {
    lines.push('    binding.btnAction.background = GradientDrawable().apply {');
    if (background) {
      lines.push(`        setColor(${background.androidProperty}.toColorInt())`);
    }
    if (radius) {
      if (height) {
        lines.push(`        cornerRadius = ${height.androidProperty}.toPx() / 2f`);
      } else {
        lines.push('        cornerRadius = binding.btnAction.height / 2f');
      }
    }
    lines.push('    }');
  }

  for (const hit of skipped) {
    lines.push(`    // TODO: ${hit.field} skipped: ${hit.reason}`);
  }

  lines.push('}');
  lines.push('');
  lines.push('private fun Float.toPx(): Float = this * resources.displayMetrics.density');

  return `${lines.join('\n')}\n`;
}

function generateReport({ button, textNode, hits, skipped }) {
  return `# Android Button Codegen Report

## 1. Source

| Item | Value |
| --- | --- |
| Component | \`${button.componentSetName}\` |
| Button node | \`${button.id}\` |
| Button variant | \`${JSON.stringify(button.variant)}\` |
| Text node | \`${textNode?.id ?? ''}\` |

## 2. Generated Files

| File | Purpose |
| --- | --- |
| \`button-preview.xml\` | DefaultButton XML snippet. |
| \`ButtonPreviewApplyTokens.kt\` | Kotlin applyTokens snippet. |

## 3. Used Token Hits

${tokenTable(hits.filter((hit) => hit.status === 'match'))}

## 4. Skipped Fields

${skipped.length > 0 ? tokenTable(skipped) : 'No skipped token fields.'}

## 5. Validation Boundary

This codegen output is a snippet only. It has not been compiled, rendered, or visually compared with Figma.
`;
}

function tokenTable(hits) {
  if (hits.length === 0) {
    return 'No token records.';
  }

  const rows = hits.map((hit) =>
    `| \`${hit.field}\` | \`${hit.figmaValue == null ? '' : JSON.stringify(hit.figmaValue)}\` | \`${hit.tokenName ?? ''}\` | \`${hit.androidProperty ?? ''}\` | \`${hit.status}\` | \`${hit.matchedMode ?? ''}\` | ${hit.reason ?? ''} |`,
  );

  return [
    '| Field | Figma | Token | Android | Status | Mode | Reason |',
    '| --- | --- | --- | --- | --- | --- | --- |',
    ...rows,
  ].join('\n');
}
