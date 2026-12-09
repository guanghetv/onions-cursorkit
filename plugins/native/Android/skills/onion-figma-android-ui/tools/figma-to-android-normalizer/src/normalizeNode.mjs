import { parseVariant } from './parseVariant.mjs';

const STRUCTURAL_NODE_FIELDS = new Set([
  'id',
  'name',
  'type',
  'layout',
  'x',
  'y',
  'width',
  'height',
  'rotation',
  'absoluteBoundingBox',
  'absoluteRenderBounds',
  'constraints',
  'zIndex',
  'fills',
  'strokes',
  'strokeWeight',
  'borderRadius',
  'cornerRadius',
  'rectangleCornerRadii',
  'effects',
  'opacity',
  'imageRef',
  'image',
  'exportSettings',
  'children',
  'text',
  'textStyle',
]);

function inferRole(node, componentSetName) {
  const name = node.name ?? '';
  const type = node.type ?? '';

  if (componentSetName?.includes('按钮') || name.toLowerCase().includes('button')) {
    return 'button';
  }
  if (type === 'TEXT') {
    return 'text';
  }
  if (/^icon[-_]/i.test(name)) {
    return 'icon';
  }
  if (/^img[-_]/i.test(name)) {
    return 'image';
  }
  if (type === 'COMPONENT' || type === 'INSTANCE') {
    return 'component';
  }
  if (type === 'FRAME' || type === 'GROUP' || type === 'COMPONENT_SET') {
    return 'container';
  }
  return 'unknown';
}

function isRef(value) {
  return typeof value === 'string' && /^[a-z]+_[A-Z0-9]+$/i.test(value);
}

function clone(value) {
  if (value == null || typeof value !== 'object') {
    return value;
  }
  return JSON.parse(JSON.stringify(value));
}

function expandRef(value, styles, field, nodeId, fieldRefs) {
  if (!isRef(value)) {
    return { value, ref: null };
  }

  const resolved = styles[value];
  fieldRefs.push({
    nodeId,
    field,
    ref: value,
    status: resolved == null ? 'missing' : 'resolved',
  });

  return {
    value: clone(resolved ?? null),
    ref: value,
  };
}

function normalizeLayout(node, styles, fieldRefs) {
  const expanded = expandRef(node.layout, styles, 'layout', node.id, fieldRefs);
  const layout = expanded.value && typeof expanded.value === 'object' ? expanded.value : {};
  const dimensions = layout.dimensions ?? {};

  return {
    ref: expanded.ref,
    mode: layout.mode ?? null,
    x: node.x ?? layout.x ?? null,
    y: node.y ?? layout.y ?? null,
    rotation: node.rotation ?? layout.rotation ?? null,
    absoluteBoundingBox: node.absoluteBoundingBox ?? layout.absoluteBoundingBox ?? null,
    absoluteRenderBounds: node.absoluteRenderBounds ?? layout.absoluteRenderBounds ?? null,
    constraints: node.constraints ?? layout.constraints ?? {},
    zIndex: node.zIndex ?? layout.zIndex ?? null,
    justifyContent: layout.justifyContent ?? null,
    alignItems: layout.alignItems ?? null,
    gap: layout.gap ?? null,
    padding: layout.padding ?? null,
    width: dimensions.width ?? layout.width ?? node.width ?? null,
    height: dimensions.height ?? layout.height ?? node.height ?? null,
    sizing: layout.sizing ?? {},
    raw: layout,
  };
}

function normalizeText(node, styles, fieldRefs) {
  const expanded = expandRef(node.textStyle, styles, 'textStyle', node.id, fieldRefs);
  const style = expanded.value && typeof expanded.value === 'object' ? expanded.value : {};

  return {
    characters: node.text ?? null,
    styleRef: expanded.ref,
    fontFamily: style.fontFamily ?? null,
    fontStyle: style.fontStyle ?? null,
    fontWeight: style.fontWeight ?? null,
    fontSize: style.fontSize ?? null,
    lineHeight: style.lineHeight ?? null,
    letterSpacing: style.letterSpacing ?? null,
    textAlignHorizontal: style.textAlignHorizontal ?? null,
    textAlignVertical: style.textAlignVertical ?? null,
    raw: style,
  };
}

function normalizeVisual(node, styles, fieldRefs) {
  const fills = expandRef(node.fills, styles, 'fills', node.id, fieldRefs);
  const strokes = expandRef(node.strokes, styles, 'strokes', node.id, fieldRefs);

  return {
    fillsRef: fills.ref,
    fills: Array.isArray(fills.value) ? fills.value : [],
    strokesRef: strokes.ref,
    strokes: Array.isArray(strokes.value) ? strokes.value : [],
    strokeWeight: node.strokeWeight ?? null,
    borderRadius: node.borderRadius ?? node.cornerRadius ?? null,
    rectangleCornerRadii: node.rectangleCornerRadii ?? null,
    effects: Array.isArray(node.effects) ? node.effects : [],
    opacity: node.opacity ?? null,
    raw: {
      fills: fills.value,
      strokes: strokes.value,
      strokeWeight: node.strokeWeight ?? null,
      borderRadius: node.borderRadius ?? node.cornerRadius ?? null,
      rectangleCornerRadii: node.rectangleCornerRadii ?? null,
      effects: Array.isArray(node.effects) ? node.effects : [],
      opacity: node.opacity ?? null,
    },
  };
}

function normalizeResources(node) {
  const resources = [];
  if (node.imageRef != null) {
    resources.push({
      kind: 'image',
      imageRef: node.imageRef,
      exportSettings: node.exportSettings ?? null,
    });
  }
  if (node.image != null) {
    resources.push({
      kind: 'image',
      image: node.image,
      exportSettings: node.exportSettings ?? null,
    });
  }
  if (node.type === 'IMAGE' || node.type === 'IMAGE-SVG') {
    resources.push({
      kind: 'image',
      nodeType: node.type,
      exportSettings: node.exportSettings ?? null,
    });
  }
  return resources;
}

function collectUnknownFields(node) {
  return Object.keys(node)
    .filter((key) => !STRUCTURAL_NODE_FIELDS.has(key))
    .map((key) => ({
      field: key,
      value: node[key],
    }));
}

function componentSetNameFor(node, components, componentSets) {
  const component = components[node.id];
  if (!component?.componentSetId) {
    return '';
  }
  return componentSets[component.componentSetId]?.name ?? '';
}

function normalizeOneNode(node, context, parentId = null) {
  const componentSetName = componentSetNameFor(node, context.components, context.componentSets);
  const normalized = {
    id: node.id ?? '',
    name: node.name ?? '',
    type: node.type ?? '',
    parentId,
    role: inferRole(node, componentSetName),
    componentSetName,
    variant: parseVariant(node.name ?? ''),
    layout: normalizeLayout(node, context.styles, context.fieldRefs),
    text: normalizeText(node, context.styles, context.fieldRefs),
    visual: normalizeVisual(node, context.styles, context.fieldRefs),
    imageRef: node.imageRef ?? null,
    exportSettings: node.exportSettings ?? null,
    resources: normalizeResources(node),
    interactions: [],
    unknownFields: collectUnknownFields(node),
    children: [],
  };

  normalized.children = (node.children ?? []).map((child) =>
    normalizeOneNode(child, context, normalized.id),
  );

  return normalized;
}

function flattenNodes(nodes) {
  return nodes.flatMap((node) => [node, ...flattenNodes(node.children ?? [])]);
}

export function normalizeMcpData(parsedMcp) {
  const structured = parsedMcp.structured ?? {};
  const metadata = structured.metadata ?? {};
  const components = metadata.components ?? {};
  const componentSets = metadata.componentSets ?? {};
  const styles = structured.globalVars?.styles ?? {};
  const fieldRefs = [];

  const context = {
    components,
    componentSets,
    styles,
    fieldRefs,
  };

  const rootNodes = (structured.nodes ?? []).map((node) => normalizeOneNode(node, context));
  const allNodes = flattenNodes(rootNodes);

  return {
    schemaVersion: 1,
    source: parsedMcp.source,
    nodes: rootNodes,
    audit: {
      nodeCount: allNodes.length,
      rootNodeCount: rootNodes.length,
      componentCount: Object.keys(components).length,
      componentSetCount: Object.keys(componentSets).length,
      styleCount: Object.keys(styles).length,
      fieldRefs,
      unknownFields: allNodes.flatMap((node) =>
        node.unknownFields.map((entry) => ({
          nodeId: node.id,
          ...entry,
        })),
      ),
    },
  };
}
