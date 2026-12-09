# Figma 转 Android Asset Exporter

将 Figma 中类似图片的节点导出到 Android 资源目录，并生成供 Codegen 使用的 `asset-manifest.json`。

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
FIGMA_TOKEN=<token> node "$SKILL_DIR/tools/figma-to-android-asset-exporter/bin/export-assets.mjs" \
  --model <normalized-design-model.json> \
  --out <android-module>/src/main
```

使用 `--dry-run` 可以只生成 manifest 结构，不调用 Figma，也不写入图片文件。

## Android 切图规则

- 所有切图资源默认导出为 2 倍 PNG。
- 按团队约定，2 倍切图资源写入 `res/drawable-xxhdpi`。
- 不要把原始 SVG 文件直接放到 Android `res/drawable`；SVG 转 VectorDrawable 属于单独确认过的流程。
- Codegen 生成的 shape XML drawable 仍放在 `res/drawable`，它们不属于 Figma 切图资源。

## 输出

```text
<android-module>/src/main/
  asset-manifest.json
  res/drawable-xxhdpi/<resource>.png
```

`figma-to-android-codegen` 会消费这个 manifest，让 XML 和 Compose 引用同一批生成资源。
