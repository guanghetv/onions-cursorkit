const TOKEN_SETS = ['global', 'semantic', 'component'];

export function flattenTokens(root) {
  const tokens = [];

  function visit(setName, object, path = []) {
    for (const [key, value] of Object.entries(object ?? {})) {
      if (!value || typeof value !== 'object') {
        continue;
      }

      if ('value' in value && 'type' in value) {
        tokens.push({
          setName,
          name: [...path, key].join('.'),
          path: [...path, key],
          value: value.value,
          type: value.type,
          description: value.description ?? '',
        });
      } else {
        visit(setName, value, [...path, key]);
      }
    }
  }

  for (const setName of TOKEN_SETS) {
    visit(setName, root[setName] ?? {});
  }
  visit('pad', root.pad ?? {});

  return tokens;
}

export function buildTokenIndex(root) {
  const tokens = flattenTokens(root);
  const byName = new Map();
  const defaultByName = new Map();
  const padByName = new Map();

  for (const token of tokens) {
    byName.set(token.name, token);
    if (token.setName === 'pad') {
      padByName.set(token.name, token);
    } else {
      defaultByName.set(token.name, token);
    }
  }

  return {
    tokens,
    byName,
    defaultByName,
    padByName,
  };
}

export function resolveTokenValue(tokenName, index, options = {}) {
  const preferPad = options.preferPad ?? false;
  const seen = options.seen ?? new Set();
  const token =
    (preferPad ? index.padByName.get(tokenName) : undefined) ??
    index.defaultByName.get(tokenName) ??
    index.padByName.get(tokenName);

  if (!token) {
    return null;
  }

  if (seen.has(token.name)) {
    throw new Error(`Circular token alias: ${[...seen, token.name].join(' -> ')}`);
  }
  seen.add(token.name);

  return {
    token,
    resolvedValue: resolveValue(token.value, index, {
      preferPad,
      seen,
    }),
  };
}

function resolveValue(value, index, options) {
  if (typeof value !== 'string') {
    return value;
  }

  const alias = value.match(/^\{(.+)}$/);
  if (!alias) {
    return value;
  }

  const resolved = resolveTokenValue(alias[1], index, options);
  return resolved ? resolved.resolvedValue : value;
}

export function tokenToKotlinName(tokenName) {
  return tokenName
    .split(/[-_.]+/)
    .filter(Boolean)
    .map((part, index) => {
      const normalized = part.toLowerCase();
      if (index === 0) {
        return normalized;
      }
      return normalized.charAt(0).toUpperCase() + normalized.slice(1);
    })
    .join('');
}

export function androidNumberFromTokenValue(value, type) {
  if (typeof value === 'number') {
    return value;
  }
  if (typeof value !== 'string') {
    return null;
  }

  if (type === 'opacity' && value.endsWith('%')) {
    return Number(value.slice(0, -1)) / 100;
  }
  if (type === 'lineHeights' && value.endsWith('%')) {
    return Number(value.slice(0, -1)) / 100;
  }

  const number = Number(value.replace(/px$/, ''));
  if (!Number.isFinite(number)) {
    return null;
  }

  if (
    [
      'sizing',
      'spacing',
      'borderRadius',
      'borderWidth',
      'fontSizes',
      'letterSpacing',
      'paragraphSpacing',
    ].includes(type)
  ) {
    return number / 2;
  }

  return number;
}

export function figmaNumberToAndroid(value) {
  if (value == null) {
    return null;
  }
  if (typeof value === 'number') {
    return value / 2;
  }
  if (typeof value === 'string') {
    const number = Number(value.replace(/px$/, ''));
    return Number.isFinite(number) ? number / 2 : null;
  }
  return null;
}

export function normalizeColor(value) {
  return typeof value === 'string' ? value.trim().toUpperCase() : value;
}
