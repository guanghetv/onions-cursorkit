import { mkdir, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';

function flattenNodes(nodes) {
  return nodes.flatMap((node) => [node, ...flattenNodes(node.children ?? [])]);
}

function resourceName(value) {
  const base = String(value ?? 'figma_asset')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '');
  const normalized = base || 'figma_asset';
  return /^[a-z]/.test(normalized) ? normalized : `figma_${normalized}`;
}

function assetFormat(node) {
  // Android slicing policy: export 2x raster assets and place them in drawable-xxhdpi.
  // VectorDrawable conversion is a separate flow; do not put raw SVG into Android drawable.
  return 'png';
}

function hasImageEvidence(node) {
  return Boolean(
    node.role === 'image' ||
      node.type === 'IMAGE' ||
      node.type === 'IMAGE-SVG' ||
      node.imageRef ||
      node.resources?.some((resource) => resource.kind === 'image'),
  );
}

export function collectAssetRequests(model, options = {}) {
  const seen = new Set();
  return flattenNodes(model.nodes ?? [])
    .filter(hasImageEvidence)
    .map((node) => {
      const format = options.format ?? assetFormat(node);
      const name = resourceName(`${options.prefix ?? 'figma'}_${node.name || node.id}`);
      return {
        nodeId: node.id,
        nodeName: node.name,
        format,
        scale: Number(options.scale ?? 2),
        resourceName: name,
        fileName: `${name}.${format}`,
      };
    })
    .filter((asset) => {
      if (seen.has(asset.nodeId)) {
        return false;
      }
      seen.add(asset.nodeId);
      return true;
    });
}

function figmaImagesUrl(fileKey, assets) {
  const params = new URLSearchParams();
  params.set('ids', assets.map((asset) => asset.nodeId).join(','));
  params.set('format', assets[0]?.format ?? 'png');
  params.set('scale', String(assets[0]?.scale ?? 2));
  return `https://api.figma.com/v1/images/${fileKey}?${params.toString()}`;
}

async function fetchJson(url, token) {
  const response = await fetch(url, {
    headers: {
      'X-Figma-Token': token,
    },
  });
  if (!response.ok) {
    throw new Error(`Figma images API failed: ${response.status} ${response.statusText}`);
  }
  return response.json();
}

async function download(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Asset download failed: ${response.status} ${response.statusText}`);
  }
  return Buffer.from(await response.arrayBuffer());
}

function targetPath(outDir, asset) {
  const folder = 'res/drawable-xxhdpi';
  return resolve(outDir, folder, asset.fileName);
}

export async function exportFigmaAssets(model, options = {}) {
  const outDir = resolve(String(options.outDir));
  const assets = collectAssetRequests(model, options);
  const fileKey = options.fileKey ?? model.source?.fileKey;
  const token = options.token ?? process.env.FIGMA_TOKEN;
  const manifest = {
    schemaVersion: 1,
    source: {
      fileKey: fileKey ?? '',
      nodeId: model.source?.nodeId ?? '',
    },
    assets: assets.map((asset) => ({
      ...asset,
      status: 'pending',
      targetPath: targetPath(outDir, asset),
    })),
    summary: {
      total: assets.length,
      exported: 0,
      skipped: 0,
    },
  };

  if (assets.length === 0) {
    return manifest;
  }
  if (options.dryRun) {
    manifest.assets = manifest.assets.map((asset) => ({ ...asset, status: 'dry-run' }));
    manifest.summary.skipped = assets.length;
    return manifest;
  }
  if (!fileKey) {
    throw new Error('Missing Figma fileKey. Pass --file-key or include source.fileKey in normalized model.');
  }
  if (!token) {
    throw new Error('Missing Figma token. Set FIGMA_TOKEN or pass --token.');
  }

  const grouped = Map.groupBy ? Map.groupBy(assets, (asset) => `${asset.format}:${asset.scale}`) : groupByFormatScale(assets);
  for (const groupAssets of grouped.values()) {
    const response = await fetchJson(figmaImagesUrl(fileKey, groupAssets), token);
    for (const asset of groupAssets) {
      const imageUrl = response.images?.[asset.nodeId];
      const manifestAsset = manifest.assets.find((entry) => entry.nodeId === asset.nodeId);
      if (!imageUrl) {
        manifestAsset.status = 'missing-url';
        manifestAsset.reason = 'Figma did not return an image URL for this node.';
        manifest.summary.skipped += 1;
        continue;
      }
      const data = await download(imageUrl);
      const path = targetPath(outDir, asset);
      await mkdir(dirname(path), { recursive: true });
      await writeFile(path, data);
      manifestAsset.status = 'exported';
      manifestAsset.url = imageUrl;
      manifestAsset.byteSize = data.length;
      manifestAsset.androidReference = `@drawable/${asset.resourceName}`;
      manifest.summary.exported += 1;
    }
  }

  return manifest;
}

function groupByFormatScale(assets) {
  const map = new Map();
  for (const asset of assets) {
    const key = `${asset.format}:${asset.scale}`;
    const group = map.get(key) ?? [];
    group.push(asset);
    map.set(key, group);
  }
  return map;
}
