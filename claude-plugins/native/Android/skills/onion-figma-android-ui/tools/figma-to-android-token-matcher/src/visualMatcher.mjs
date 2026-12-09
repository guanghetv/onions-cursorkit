import {
  androidNumberFromTokenValue,
  normalizeColor,
  tokenToKotlinName,
} from './tokenUtils.mjs';

function flattenNodes(nodes) {
  return nodes.flatMap((node) => [node, ...flattenNodes(node.children ?? [])]);
}

function findGlobalTokenByValue(index, type, rawValue, normalize = (value) => value) {
  const expected = normalize(rawValue);
  return index.tokens.find(
    (token) => token.setName === 'global' && token.type === type && normalize(token.value) === expected,
  );
}

function normalizePx(value) {
  if (value == null) {
    return null;
  }
  if (typeof value === 'number') {
    return `${value}px`;
  }
  const text = String(value).trim();
  if (/^-?\d+(\.\d+)?$/.test(text)) {
    return `${text}px`;
  }
  return text;
}

function normalizePercent(value) {
  if (value == null) {
    return null;
  }
  if (typeof value === 'number') {
    return value <= 1 ? `${value * 100}%` : `${value}%`;
  }
  const text = String(value).trim();
  if (/^-?\d+(\.\d+)?$/.test(text)) {
    return `${text}%`;
  }
  return text;
}

function makeMatch({ node, field, figmaValue, token, androidValue, normalizedFigmaValue }) {
  return {
    nodeId: node.id,
    field,
    figmaValue,
    normalizedFigmaValue,
    figmaAndroidValue: androidValue,
    tokenName: token.name,
    androidProperty: `OITokens.${tokenToKotlinName(token.name)}`,
    tokenType: token.type,
    tokenValue: token.value,
    androidValue,
    status: 'match',
    matchedMode: 'global',
    reason: 'Figma visual value matches a global token exactly.',
  };
}

function makeMissing({ node, field, figmaValue, normalizedFigmaValue, expectedTokenType }) {
  return {
    nodeId: node.id,
    field,
    figmaValue,
    normalizedFigmaValue,
    expectedTokenType,
    status: 'missing-token',
    reason: `No global ${expectedTokenType} token found for ${normalizedFigmaValue}.`,
  };
}

function makeUnsupported({ node, field, figmaValue, reason }) {
  return {
    nodeId: node.id,
    field,
    figmaValue,
    status: 'unsupported',
    reason,
  };
}

function matchColor({ node, field, value, index }) {
  if (value == null) {
    return [];
  }
  if (typeof value !== 'string' || !value.startsWith('#')) {
    return [
      makeUnsupported({
        node,
        field,
        figmaValue: value,
        reason: 'Only solid hex color values are matched in this stage.',
      }),
    ];
  }

  const normalized = normalizeColor(value);
  const token = findGlobalTokenByValue(index, 'color', normalized, normalizeColor);
  if (!token) {
    return [
      makeMissing({
        node,
        field,
        figmaValue: value,
        normalizedFigmaValue: normalized,
        expectedTokenType: 'color',
      }),
    ];
  }

  return [
    makeMatch({
      node,
      field,
      figmaValue: value,
      normalizedFigmaValue: normalized,
      token,
      androidValue: normalized,
    }),
  ];
}

function matchSimple({ node, field, value, tokenType, index, normalize, androidValue }) {
  if (value == null) {
    return [];
  }
  const normalized = normalize(value);
  const token = findGlobalTokenByValue(index, tokenType, normalized, normalize);
  if (!token) {
    return [
      makeMissing({
        node,
        field,
        figmaValue: value,
        normalizedFigmaValue: normalized,
        expectedTokenType: tokenType,
      }),
    ];
  }
  return [
    makeMatch({
      node,
      field,
      figmaValue: value,
      normalizedFigmaValue: normalized,
      token,
      androidValue: androidValue(token.value, token.type, normalized),
    }),
  ];
}

function collectFillMatches(node, index) {
  const fills = node.visual?.fills ?? [];
  if (fills.length === 0) {
    return [];
  }
  const hits = [];
  if (fills.length > 1) {
    hits.push(
      makeUnsupported({
        node,
        field: 'visual.fills',
        figmaValue: fills,
        reason: 'Multiple fills are detected. Only individual solid colors are matched in this stage.',
      }),
    );
  }
  fills.forEach((fill, indexInFills) => {
    hits.push(...matchColor({ node, field: `visual.fills[${indexInFills}]`, value: fill, index }));
  });
  return hits;
}

function collectStrokeMatches(node, index) {
  const hits = [];
  const strokes = node.visual?.strokes ?? [];
  if (strokes.length > 1) {
    hits.push(
      makeUnsupported({
        node,
        field: 'visual.strokes',
        figmaValue: strokes,
        reason: 'Multiple strokes are detected. Only individual solid stroke colors are matched in this stage.',
      }),
    );
  }
  strokes.forEach((stroke, indexInStrokes) => {
    hits.push(...matchColor({ node, field: `visual.strokes[${indexInStrokes}]`, value: stroke, index }));
  });

  hits.push(
    ...matchSimple({
      node,
      field: 'visual.strokeWeight',
      value: node.visual?.strokeWeight,
      tokenType: 'borderWidth',
      index,
      normalize: normalizePx,
      androidValue: (value, type) => androidNumberFromTokenValue(value, type),
    }),
  );
  return hits;
}

function collectTextMatches(node, index) {
  const hits = [];
  hits.push(
    ...matchSimple({
      node,
      field: 'text.fontWeight',
      value: node.text?.fontWeight,
      tokenType: 'fontWeights',
      index,
      normalize: (value) => String(value),
      androidValue: (value) => String(value),
    }),
  );
  hits.push(
    ...matchSimple({
      node,
      field: 'text.lineHeight',
      value: node.text?.lineHeight,
      tokenType: 'lineHeights',
      index,
      normalize: normalizePercent,
      androidValue: (value, type) => androidNumberFromTokenValue(value, type),
    }),
  );
  hits.push(
    ...matchSimple({
      node,
      field: 'text.letterSpacing',
      value: node.text?.letterSpacing,
      tokenType: 'letterSpacing',
      index,
      normalize: normalizePx,
      androidValue: (value, type) => androidNumberFromTokenValue(value, type),
    }),
  );
  return hits;
}

function collectOtherVisualReports(node, index) {
  const hits = [];
  hits.push(
    ...matchSimple({
      node,
      field: 'visual.opacity',
      value: node.visual?.opacity,
      tokenType: 'opacity',
      index,
      normalize: normalizePercent,
      androidValue: (value, type) => androidNumberFromTokenValue(value, type),
    }),
  );
  if (node.visual?.rectangleCornerRadii != null) {
    hits.push(
      makeUnsupported({
        node,
        field: 'visual.rectangleCornerRadii',
        figmaValue: node.visual.rectangleCornerRadii,
        reason: 'Per-corner radius requires Android shape strategy and is reported for later handling.',
      }),
    );
  }
  if ((node.visual?.effects ?? []).length > 0) {
    hits.push(
      makeUnsupported({
        node,
        field: 'visual.effects',
        figmaValue: node.visual.effects,
        reason: 'Effects/shadows/blur are recognized but not converted in this stage.',
      }),
    );
  }
  return hits;
}

export function matchVisualTokens(model, index) {
  return flattenNodes(model.nodes ?? []).flatMap((node) => [
    ...collectFillMatches(node, index),
    ...collectStrokeMatches(node, index),
    ...collectTextMatches(node, index),
    ...collectOtherVisualReports(node, index),
  ]);
}
