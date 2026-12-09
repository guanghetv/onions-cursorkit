function extractYamlBlock(content) {
  const match = content.match(/```ya?ml\s*([\s\S]*?)```/i);
  return match ? match[1].trimEnd() : '';
}

function extractInlineBacktick(content, key) {
  const escaped = key.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const match = content.match(new RegExp('`' + escaped + '`[：:]\\s*`([^`]+)`'));
  return match?.[1] ?? '';
}

function extractFigmaUrl(content) {
  const match = content.match(/https:\/\/www\.figma\.com\/[^\s`)]+/);
  return match?.[0] ?? '';
}

function parseScalar(value) {
  const trimmed = value.trim();
  if (trimmed === "''" || trimmed === '""') {
    return '';
  }
  if (
    (trimmed.startsWith("'") && trimmed.endsWith("'")) ||
    (trimmed.startsWith('"') && trimmed.endsWith('"'))
  ) {
    return trimmed.slice(1, -1);
  }
  if (/^-?\d+(\.\d+)?$/.test(trimmed)) {
    return Number(trimmed);
  }
  return trimmed;
}

function parseKeyValue(line) {
  const trimmed = line.trim();
  if (trimmed.endsWith(':')) {
    return {
      key: trimmed.slice(0, -1).trim(),
      value: undefined,
      hasValue: false,
    };
  }

  const match = trimmed.match(/^(.+?):\s+(.+)$/);
  if (!match) {
    return null;
  }

  return {
    key: match[1].trim(),
    value: parseScalar(match[2]),
    hasValue: true,
  };
}

function indentOf(line) {
  return line.match(/^ */)?.[0].length ?? 0;
}

function parseBlock(lines, startIndex, indent) {
  const result = {};
  let index = startIndex;

  while (index < lines.length) {
    const line = lines[index];
    if (!line.trim()) {
      index += 1;
      continue;
    }

    const currentIndent = indentOf(line);
    if (currentIndent < indent) {
      break;
    }
    if (currentIndent > indent) {
      index += 1;
      continue;
    }

    const trimmed = line.trim();
    if (trimmed.startsWith('- ')) {
      break;
    }

    const pair = parseKeyValue(line);
    if (!pair) {
      index += 1;
      continue;
    }

    if (pair.hasValue) {
      result[pair.key] = pair.value;
      index += 1;
      continue;
    }

    const next = nextMeaningfulLine(lines, index + 1);
    if (!next || next.indent <= currentIndent) {
      result[pair.key] = {};
      index += 1;
      continue;
    }

    if (next.line.trim().startsWith('- ')) {
      const parsed = parseArray(lines, index + 1, next.indent);
      result[pair.key] = parsed.value;
      index = parsed.nextIndex;
    } else {
      const parsed = parseBlock(lines, index + 1, next.indent);
      result[pair.key] = parsed.value;
      index = parsed.nextIndex;
    }
  }

  return { value: result, nextIndex: index };
}

function parseArray(lines, startIndex, indent) {
  const result = [];
  let index = startIndex;

  while (index < lines.length) {
    const line = lines[index];
    if (!line.trim()) {
      index += 1;
      continue;
    }

    const currentIndent = indentOf(line);
    if (currentIndent < indent) {
      break;
    }
    if (currentIndent > indent) {
      index += 1;
      continue;
    }

    const trimmed = line.trim();
    if (!trimmed.startsWith('- ')) {
      break;
    }

    const itemText = trimmed.slice(2).trim();
    const itemPair = parseKeyValue(itemText);
    if (!itemPair) {
      result.push(parseScalar(itemText));
      index += 1;
      continue;
    }

    const item = {};
    if (itemPair.hasValue) {
      item[itemPair.key] = itemPair.value;
      index += 1;
    } else {
      const next = nextMeaningfulLine(lines, index + 1);
      if (next && next.indent > currentIndent) {
        const parsed = parseBlock(lines, index + 1, next.indent);
        item[itemPair.key] = parsed.value;
        index = parsed.nextIndex;
      } else {
        item[itemPair.key] = {};
        index += 1;
      }
    }

    const parsedChildren = parseBlock(lines, index, indent + 2);
    Object.assign(item, parsedChildren.value);
    index = parsedChildren.nextIndex;
    result.push(item);
  }

  return { value: result, nextIndex: index };
}

function nextMeaningfulLine(lines, startIndex) {
  for (let index = startIndex; index < lines.length; index += 1) {
    const line = lines[index];
    if (line.trim()) {
      return { line, indent: indentOf(line), index };
    }
  }
  return null;
}

function parseYamlSubset(yaml) {
  if (!yaml) {
    return {};
  }
  const lines = yaml.split(/\r?\n/);
  return parseBlock(lines, 0, 0).value;
}

export function parseMcpResult(content, options = {}) {
  const yaml = extractYamlBlock(content);
  const parsed = parseYamlSubset(yaml);
  const metadata = parsed.metadata ?? {};

  return {
    raw: content,
    structured: parsed,
    source: {
      url: options.url ?? extractFigmaUrl(content),
      fileKey: options.fileKey ?? extractInlineBacktick(content, 'fileKey'),
      nodeId: options.nodeId ?? extractInlineBacktick(content, 'nodeId'),
      figmaFileName: metadata.name ?? '',
      densityPolicy: options.densityPolicy ?? '2x',
      target: options.target ?? 'component',
      inputPath: options.inputPath ?? '',
    },
  };
}
