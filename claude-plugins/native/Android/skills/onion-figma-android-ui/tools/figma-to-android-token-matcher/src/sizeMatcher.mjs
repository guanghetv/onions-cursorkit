import { androidNumberFromTokenValue, figmaNumberToAndroid, tokenToKotlinName } from './tokenUtils.mjs';

const FIELD_TO_TOKEN_TYPE = {
  'layout.width': 'sizing',
  'layout.height': 'sizing',
  'layout.padding.top': 'spacing',
  'layout.padding.right': 'spacing',
  'layout.padding.bottom': 'spacing',
  'layout.padding.left': 'spacing',
  'layout.gap': 'spacing',
  'text.fontSize': 'fontSizes',
  'visual.borderRadius': 'borderRadius',
};

function flattenNodes(nodes) {
  return nodes.flatMap((node) => [node, ...flattenNodes(node.children ?? [])]);
}

function normalizeFigmaPx(value) {
  if (value == null) {
    return null;
  }
  if (typeof value === 'number') {
    return `${value}px`;
  }
  const text = String(value).trim();
  if (!text) {
    return null;
  }
  if (/^-?\d+(\.\d+)?$/.test(text)) {
    return `${text}px`;
  }
  return text;
}

function parsePadding(padding) {
  if (typeof padding !== 'string') {
    return [];
  }
  const parts = padding.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) {
    return [];
  }
  const [top, right, bottom, left] =
    parts.length === 1
      ? [parts[0], parts[0], parts[0], parts[0]]
      : parts.length === 2
        ? [parts[0], parts[1], parts[0], parts[1]]
        : parts.length === 3
          ? [parts[0], parts[1], parts[2], parts[1]]
          : [parts[0], parts[1], parts[2], parts[3]];

  return [
    ['layout.padding.top', top],
    ['layout.padding.right', right],
    ['layout.padding.bottom', bottom],
    ['layout.padding.left', left],
  ];
}

function collectSizeFields(node) {
  const fields = [];
  if (node.layout?.width != null) {
    fields.push(['layout.width', node.layout.width]);
  }
  if (node.layout?.height != null) {
    fields.push(['layout.height', node.layout.height]);
  }
  if (node.layout?.padding != null) {
    fields.push(...parsePadding(node.layout.padding));
  }
  if (node.layout?.gap != null) {
    fields.push(['layout.gap', node.layout.gap]);
  }
  if (node.text?.fontSize != null) {
    fields.push(['text.fontSize', node.text.fontSize]);
  }
  if (node.visual?.borderRadius != null) {
    fields.push(['visual.borderRadius', node.visual.borderRadius]);
  }
  return fields;
}

function findGlobalTokenByRawValue(index, type, rawValue) {
  return index.tokens.find(
    (token) => token.setName === 'global' && token.type === type && normalizeFigmaPx(token.value) === rawValue,
  );
}

function toHit(node, field, figmaValue, token, index) {
  const expectedType = FIELD_TO_TOKEN_TYPE[field];
  const rawValue = normalizeFigmaPx(figmaValue);
  if (rawValue === '0px') {
    return {
      nodeId: node.id,
      field,
      figmaValue,
      normalizedFigmaValue: rawValue,
      figmaAndroidValue: 0,
      status: 'not-applicable',
      reason: '0px is emitted as literal 0 and does not require an OITokens property.',
    };
  }
  const figmaAndroidValue =
    expectedType === 'borderRadius' && rawValue === '999px' ? 'capsule' : figmaNumberToAndroid(rawValue);

  if (!token) {
    return {
      nodeId: node.id,
      field,
      figmaValue,
      normalizedFigmaValue: rawValue,
      expectedTokenType: expectedType,
      status: 'missing-token',
      reason: `No global ${expectedType} token found for ${rawValue}.`,
    };
  }

  const androidValue =
    expectedType === 'borderRadius' && rawValue === '999px'
      ? 'capsule'
      : androidNumberFromTokenValue(token.value, token.type);

  return {
    nodeId: node.id,
    field,
    figmaValue,
    normalizedFigmaValue: rawValue,
    figmaAndroidValue,
    tokenName: token.name,
    androidProperty: `OITokens.${tokenToKotlinName(token.name)}`,
    tokenType: token.type,
    tokenValue: token.value,
    androidValue,
    status: 'match',
    matchedMode: 'global',
    reason: 'Figma size value matches a global token exactly.',
  };
}

export function matchSizeTokens(model, index) {
  return flattenNodes(model.nodes ?? []).flatMap((node) =>
    collectSizeFields(node).map(([field, value]) => {
      const expectedType = FIELD_TO_TOKEN_TYPE[field];
      const rawValue = normalizeFigmaPx(value);
      const token = findGlobalTokenByRawValue(index, expectedType, rawValue);
      return toHit(node, field, value, token, index);
    }),
  );
}
