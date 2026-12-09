import {
  androidNumberFromTokenValue,
  figmaNumberToAndroid,
  normalizeColor,
  resolveTokenValue,
  tokenToKotlinName,
} from './tokenUtils.mjs';

const SIZE_TO_SUFFIX = {
  small: 'sm',
  sm: 'sm',
  medium: 'md',
  md: 'md',
  large: 'lg',
  lg: 'lg',
  huge: 'hg',
  hg: 'hg',
};

function flattenNodes(nodes) {
  return nodes.flatMap((node) => [node, ...flattenNodes(node.children ?? [])]);
}

function firstTextChild(node) {
  return flattenNodes(node.children ?? []).find((child) => child.role === 'text');
}

function tokenRecord({ node, field, figmaValue, tokenName, index, compare = 'number' }) {
  const defaultResolved = resolveTokenValue(tokenName, index, { preferPad: false });
  const padResolved = resolveTokenValue(tokenName, index, { preferPad: true });

  if (!defaultResolved) {
    return {
      nodeId: node.id,
      field,
      figmaValue,
      tokenName,
      androidProperty: `OITokens.${tokenToKotlinName(tokenName)}`,
      status: 'missing-token',
      reason: `Token ${tokenName} not found in tokens.json`,
    };
  }

  const defaultAndroid = androidValue(defaultResolved, compare);
  const padAndroid = padResolved ? androidValue(padResolved, compare) : null;
  const figmaAndroid = figmaValueForCompare(figmaValue, compare);
  const matchTarget = matchStatus(figmaAndroid, defaultAndroid, padAndroid, compare);

  return {
    nodeId: node.id,
    field,
    figmaValue,
    figmaAndroidValue: figmaAndroid,
    tokenName,
    androidProperty: `OITokens.${tokenToKotlinName(tokenName)}`,
    tokenType: defaultResolved.token.type,
    defaultTokenValue: defaultResolved.resolvedValue,
    defaultAndroidValue: defaultAndroid,
    padTokenValue: padResolved?.resolvedValue ?? null,
    padAndroidValue: padAndroid,
    status: matchTarget.status,
    matchedMode: matchTarget.mode,
    reason: matchTarget.reason,
  };
}

function androidValue(resolved, compare) {
  if (compare === 'capsuleRadius') {
    return String(resolved.resolvedValue) === '999px' ? 'capsule' : resolved.resolvedValue;
  }
  if (compare === 'color' || compare === 'string') {
    return resolved.resolvedValue;
  }
  return androidNumberFromTokenValue(resolved.resolvedValue, resolved.token.type);
}

function figmaValueForCompare(value, compare) {
  if (compare === 'capsuleRadius') {
    return String(value) === '999px' ? 'capsule' : value;
  }
  if (compare === 'color') {
    return normalizeColor(value);
  }
  if (compare === 'string') {
    return value == null ? null : String(value);
  }
  return figmaNumberToAndroid(value);
}

function valuesEqual(a, b, compare) {
  if (a == null || b == null) {
    return false;
  }
  if (compare === 'color') {
    return normalizeColor(a) === normalizeColor(b);
  }
  if (compare === 'capsuleRadius') {
    return a === b;
  }
  if (compare === 'string') {
    return String(a) === String(b);
  }
  return Math.abs(Number(a) - Number(b)) < 0.0001;
}

function matchStatus(figmaAndroid, defaultAndroid, padAndroid, compare) {
  if (valuesEqual(figmaAndroid, defaultAndroid, compare)) {
    return {
      status: 'match',
      mode: 'default',
      reason: 'Figma value matches default token value.',
    };
  }

  if (valuesEqual(figmaAndroid, padAndroid, compare)) {
    return {
      status: 'match',
      mode: 'pad',
      reason: 'Figma value matches Pad token override.',
    };
  }

  return {
    status: 'mismatch',
    mode: null,
    reason: 'Figma value does not match default or Pad token value.',
  };
}

function themeBackgroundToken(variant) {
  if (variant.disabled === 'yes') {
    return 'oi-button-color-bg-disabled';
  }
  if (variant.theme === 'yellow') {
    return 'oi-button-color-bg-yellow';
  }
  if (variant.theme === 'dark') {
    return 'oi-button-color-bg-dark';
  }
  if (variant.theme === 'white') {
    return 'oi-button-color-bg-white';
  }
  return null;
}

function textColorToken(variant) {
  if (variant.theme === 'dark') {
    return 'oi-button-color-text-light';
  }
  if (variant.theme === 'yellow' || variant.theme === 'white') {
    return 'oi-button-color-text-dark';
  }
  return null;
}

function fontWeightToken(sizeSuffix) {
  if (sizeSuffix === 'hg' || sizeSuffix === 'lg') {
    return 'oi-button-font-weight-hg';
  }
  if (sizeSuffix === 'md' || sizeSuffix === 'sm') {
    return 'oi-button-font-weight-md';
  }
  return null;
}

export function matchButtonNode(node, index) {
  if (node.componentSetName !== '圆形按钮') {
    return [];
  }

  const hits = [];
  const variant = node.variant ?? {};
  const sizeSuffix = SIZE_TO_SUFFIX[variant.size];
  const textNode = firstTextChild(node);

  if (!sizeSuffix) {
    hits.push({
      nodeId: node.id,
      field: 'variant.size',
      figmaValue: variant.size ?? null,
      status: 'missing-token',
      reason: 'Unknown button size variant.',
    });
    return hits;
  }

  hits.push(
    tokenRecord({
      node,
      field: 'layout.height',
      figmaValue: node.layout?.height,
      tokenName: `oi-button-size-${sizeSuffix}`,
      index,
    }),
  );

  hits.push(
    tokenRecord({
      node,
      field: 'layout.padding.horizontal',
      figmaValue: extractHorizontalPadding(node.layout?.padding),
      tokenName: `oi-button-padding-x-${sizeSuffix}`,
      index,
    }),
  );

  hits.push(
    tokenRecord({
      node: textNode ?? node,
      field: 'text.fontSize',
      figmaValue: textNode?.text?.fontSize ?? null,
      tokenName: `oi-button-font-size-${sizeSuffix}`,
      index,
    }),
  );

  const fontWeight = fontWeightToken(sizeSuffix);
  if (fontWeight) {
    hits.push(
      tokenRecord({
        node: textNode ?? node,
        field: 'text.fontWeight',
        figmaValue: textNode?.text?.fontWeight ?? null,
        tokenName: fontWeight,
        index,
        compare: 'string',
      }),
    );
  }

  const backgroundToken = themeBackgroundToken(variant);
  if (backgroundToken) {
    hits.push(
      tokenRecord({
        node,
        field: 'visual.fills.background',
        figmaValue: node.visual?.fills?.[0] ?? null,
        tokenName: backgroundToken,
        index,
        compare: 'color',
      }),
    );
  }

  const textToken = textColorToken(variant);
  if (textToken) {
    hits.push(
      tokenRecord({
        node: textNode ?? node,
        field: 'text.visual.fills',
        figmaValue: textNode?.visual?.fills?.[0] ?? null,
        tokenName: textToken,
        index,
        compare: 'color',
      }),
    );
  }

  hits.push(
    tokenRecord({
      node,
      field: 'visual.borderRadius',
      figmaValue: node.visual?.borderRadius,
      tokenName: 'oi-button-radius',
      index,
      compare: 'capsuleRadius',
    }),
  );

  if (variant.icon === 'no' && variant.ShowArrow === 'no') {
    hits.push({
      nodeId: node.id,
      field: 'icon',
      figmaValue: { icon: variant.icon, ShowArrow: variant.ShowArrow },
      status: 'not-applicable',
      reason: 'Button variant has no icon or arrow, so icon size and gap tokens are not applied.',
    });
  }

  return hits;
}

function extractHorizontalPadding(padding) {
  if (typeof padding !== 'string') {
    return null;
  }
  const parts = padding.trim().split(/\s+/);
  if (parts.length === 1) {
    return parts[0];
  }
  if (parts.length === 2) {
    return parts[1];
  }
  if (parts.length === 4) {
    return parts[1];
  }
  return null;
}
