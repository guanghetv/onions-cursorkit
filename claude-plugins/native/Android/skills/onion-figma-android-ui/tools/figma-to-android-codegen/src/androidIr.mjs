import { findComponentMapping } from './componentRegistry.mjs';

function flattenNodes(nodes) {
  return nodes.flatMap((node) => [node, ...flattenNodes(node.children ?? [])]);
}

function hitKey(nodeId, field) {
  return `${nodeId}:${field}`;
}

function indexHits(tokenResult) {
  const map = new Map();
  for (const hit of tokenResult.hits ?? []) {
    map.set(hitKey(hit.nodeId, hit.field), hit);
  }
  return map;
}

function hitFor(hitIndex, node, field) {
  const hit = hitIndex.get(hitKey(node.id, field));
  return hit?.status === 'match' || hit?.status === 'not-applicable' ? hit : null;
}

function tokenRef(hit) {
  if (!hit) {
    return null;
  }
  return {
    tokenName: hit.tokenName ?? null,
    androidProperty: hit.androidProperty ?? null,
    value: hit.androidValue ?? hit.figmaAndroidValue ?? null,
    status: hit.status,
    reason: hit.reason ?? '',
  };
}

function pxToDp(value) {
  if (value == null) {
    return null;
  }
  if (typeof value === 'number') {
    return value / 2;
  }
  const number = Number(String(value).replace(/px$/, ''));
  return Number.isFinite(number) ? number / 2 : null;
}

function parsePadding(node, hitIndex) {
  return {
    top: tokenRef(hitFor(hitIndex, node, 'layout.padding.top')) ?? literal(0),
    right: tokenRef(hitFor(hitIndex, node, 'layout.padding.right')) ?? literal(null),
    bottom: tokenRef(hitFor(hitIndex, node, 'layout.padding.bottom')) ?? literal(0),
    left: tokenRef(hitFor(hitIndex, node, 'layout.padding.left')) ?? literal(null),
  };
}

function boundsFromNode(node) {
  const box = node.layout?.absoluteBoundingBox ?? node.layout?.absoluteRenderBounds ?? {};
  return {
    x: pxToDp(box.x ?? node.layout?.x),
    y: pxToDp(box.y ?? node.layout?.y),
    width: pxToDp(box.width),
    height: pxToDp(box.height),
    rotation: node.layout?.rotation ?? null,
  };
}

function sizingPolicy(node) {
  const horizontal = node.layout?.sizing?.horizontal ?? null;
  const vertical = node.layout?.sizing?.vertical ?? null;
  return {
    horizontal,
    vertical,
    widthMode: horizontal === 'fill' ? 'match-parent' : horizontal === 'hug' ? 'wrap-content' : 'fixed-or-wrap',
    heightMode: vertical === 'fill' ? 'match-parent' : vertical === 'hug' ? 'wrap-content' : 'fixed-or-wrap',
  };
}

function parseGapRef(parent, hitIndex) {
  if (!parent) {
    return literal(0);
  }
  return tokenRef(hitFor(hitIndex, parent, 'layout.gap')) ?? literal(pxToDp(parent.layout?.gap) ?? 0);
}

function childMargin(parent, index, hitIndex) {
  if (!parent || index === 0) {
    return {
      top: literal(0),
      right: literal(0),
      bottom: literal(0),
      left: literal(0),
    };
  }
  const gap = parseGapRef(parent, hitIndex);
  if (parent.layout?.mode === 'row') {
    return {
      top: literal(0),
      right: literal(0),
      bottom: literal(0),
      left: gap,
    };
  }
  if (parent.layout?.mode === 'column') {
    return {
      top: gap,
      right: literal(0),
      bottom: literal(0),
      left: literal(0),
    };
  }
  return {
    top: literal(0),
    right: literal(0),
    bottom: literal(0),
    left: literal(0),
  };
}

function layoutStrategy(node) {
  if (node.layout?.mode === 'row') {
    return 'linear-horizontal';
  }
  if (node.layout?.mode === 'column') {
    return 'linear-vertical';
  }
  if ((node.children ?? []).length > 0) {
    return 'frame-overlay';
  }
  return 'leaf';
}

function literal(value) {
  return {
    tokenName: null,
    androidProperty: null,
    value,
    status: 'literal',
    reason: 'Literal value derived from Figma or default codegen policy.',
  };
}

function firstFillHit(hitIndex, node) {
  return hitFor(hitIndex, node, 'visual.fills[0]');
}

function firstStrokeHit(hitIndex, node) {
  return hitFor(hitIndex, node, 'visual.strokes[0]');
}

function assetForNode(assetManifest, node) {
  return (assetManifest.assets ?? []).find((asset) => asset.nodeId === node.id) ?? null;
}

function mapNodeKind(node, componentMapping, asset) {
  if (asset) {
    return 'image';
  }
  if (componentMapping?.role) {
    return componentMapping.role;
  }
  if (node.role === 'text') {
    return 'text';
  }
  if (node.role === 'image' || node.type === 'IMAGE' || node.type === 'IMAGE-SVG') {
    return 'image';
  }
  return node.children?.length > 0 ? 'container' : 'view';
}

function buildIrNode(node, context, parent = null, index = 0) {
  const componentMapping = findComponentMapping(node);
  const asset = assetForNode(context.assetManifest, node);
  const kind = mapNodeKind(node, componentMapping, asset);

  return {
    id: node.id,
    name: node.name,
    sourceType: node.type,
    kind,
    component: componentMapping,
    variant: node.variant ?? {},
    text: {
      value: node.text?.characters ?? '',
      fontFamily: node.text?.fontFamily ?? null,
      fontStyle: node.text?.fontStyle ?? null,
      fontWeight: tokenRef(hitFor(context.hitIndex, node, 'text.fontWeight')),
      fontSize: tokenRef(hitFor(context.hitIndex, node, 'text.fontSize')),
      lineHeight: tokenRef(hitFor(context.hitIndex, node, 'text.lineHeight')),
      letterSpacing: tokenRef(hitFor(context.hitIndex, node, 'text.letterSpacing')),
      color: tokenRef(firstFillHit(context.hitIndex, node)),
      alignHorizontal: node.text?.textAlignHorizontal ?? null,
      alignVertical: node.text?.textAlignVertical ?? null,
    },
    layout: {
      mode: node.layout?.mode ?? 'none',
      orientation: node.layout?.mode === 'row' ? 'horizontal' : node.layout?.mode === 'column' ? 'vertical' : 'none',
      strategy: layoutStrategy(node),
      bounds: boundsFromNode(node),
      position: parent?.layout?.mode === 'none' ? 'absolute' : 'flow',
      zIndex: node.layout?.zIndex ?? index,
      constraints: node.layout?.constraints ?? {},
      sizingPolicy: sizingPolicy(node),
      width: tokenRef(hitFor(context.hitIndex, node, 'layout.width')),
      height: tokenRef(hitFor(context.hitIndex, node, 'layout.height')),
      padding: parsePadding(node, context.hitIndex),
      margin: childMargin(parent, index, context.hitIndex),
      gap: tokenRef(hitFor(context.hitIndex, node, 'layout.gap')),
      horizontalSizing: node.layout?.sizing?.horizontal ?? null,
      verticalSizing: node.layout?.sizing?.vertical ?? null,
      justifyContent: node.layout?.justifyContent ?? null,
      alignItems: node.layout?.alignItems ?? null,
    },
    visual: {
      backgroundColor: kind === 'text' ? null : tokenRef(firstFillHit(context.hitIndex, node)),
      borderColor: tokenRef(firstStrokeHit(context.hitIndex, node)),
      borderWidth: tokenRef(hitFor(context.hitIndex, node, 'visual.strokeWeight')),
      borderRadius: tokenRef(hitFor(context.hitIndex, node, 'visual.borderRadius')),
      opacity: tokenRef(hitFor(context.hitIndex, node, 'visual.opacity')),
      rawEffects: node.visual?.effects ?? [],
      rawCornerRadii: node.visual?.rectangleCornerRadii ?? null,
    },
    asset,
    children: (node.children ?? []).map((child, childIndex) => buildIrNode(child, context, node, childIndex)),
  };
}

function collectIssues(tokenResult) {
  return (tokenResult.hits ?? [])
    .filter((hit) => hit.status !== 'match' && hit.status !== 'not-applicable')
    .map((hit) => ({
      nodeId: hit.nodeId,
      field: hit.field,
      status: hit.status,
      reason: hit.reason ?? '',
    }));
}

export function buildAndroidIr(model, tokenResult, options = {}) {
  const assetManifest = options.assetManifest ?? { assets: [] };
  const hitIndex = indexHits(tokenResult);
  const context = {
    hitIndex,
    assetManifest,
  };
  const rootNodes = (model.nodes ?? []).map((node) => buildIrNode(node, context));
  const allNodes = flattenNodes(rootNodes);

  return {
    schemaVersion: 1,
    source: model.source,
    target: {
      packageName: options.packageName ?? '',
      outputName: options.outputName ?? 'FigmaGenerated',
      className: options.className ?? `${options.outputName ?? 'FigmaGenerated'}Activity`,
      layoutName: options.layoutName ?? `${String(options.outputName ?? 'FigmaGenerated').replace(/([a-z])([A-Z])/g, '$1_$2').toLowerCase()}`,
      outputMode: options.outputMode ?? 'component',
    },
    rootNodes,
    assets: assetManifest.assets ?? [],
    issues: collectIssues(tokenResult),
    summary: {
      rootNodeCount: rootNodes.length,
      nodeCount: allNodes.length,
      assetCount: assetManifest.assets?.length ?? 0,
      blockingIssueCount: collectIssues(tokenResult).length,
    },
  };
}
