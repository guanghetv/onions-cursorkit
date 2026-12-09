# Figma 转 Android Normalizer

这个工具是洋葱 Figma 转 Android 工作流中的第一个可执行步骤。

它是给 Agent 和开发者本地使用的命令行工具，不是 Android App、SDK、Gradle 插件或运行时依赖。

## 目标

Normalizer 用来把已保存的 Figma MCP 返回结果整理成稳定的中间模型，供后续工具继续消费。

```text
Figma MCP 返回
  -> Figma 转 Android Normalizer
  -> normalized-design-model.json
  -> figma-android-audit.md
```

## 它做什么

- 读取已保存的 Figma MCP 输出，支持 Markdown、纯文本或类 JSON 文件。
- 提取来源元数据：Figma URL、`fileKey`、`nodeId`、文件名、密度策略、目标类型。
- 解析当前 MCP 采集结果中的类 YAML 结构化内容。
- 展开 `layout_MP52LT`、`style_JW7EOF`、`fill_LF127D` 等引用。
- 解析 `size=huge, type=default, disabled=no` 这类组件 variant。
- 只推断结构角色，例如 `button`、`text`、`image`、`icon`、`container`。
- 输出 `normalized-design-model.json`。
- 输出 `figma-android-audit.md`。

## 它不做什么

- 不直接调用 Figma MCP。
- 不决定组件在 Android 上应该如何展示。
- 不匹配 `OITokens`。
- 不生成 XML 或 Kotlin。
- 不修改 `tokens.json` 或 `OITokens.kt`。
- 不声称视觉已经还原。

Android 展示决策属于后续阶段：

```text
normalized model
  -> Token Matcher
  -> Component Registry
  -> Android XML/ViewBinding Codegen
```

## 后续阶段契约

后续 Token Matcher 应消费 `normalized-design-model.json`，并使用这些字段：

- `node.componentSetName`：组件级语义匹配，例如 `圆形按钮`。
- `node.variant`：组件状态匹配，例如 `size=huge`、`theme=yellow`、`disabled=no`。
- `node.layout`：尺寸、padding、gap、sizing、对齐等布局依据。
- `node.visual`：fills、strokes、radius、opacity、effects 等视觉依据。
- `node.text`：characters、font family、font size、font weight、alignment 等文本依据。
- `node.audit.fieldRefs`：从 Figma 引用到展开后字段的追踪关系。

如果 Android 展示行为不明确，应由 Matcher 或 Codegen 阶段停下来确认，不要把展示假设写进 Normalizer。

## 使用方式

在 `onion-figma-android-ui` skill 目录下执行：

```bash
node tools/figma-to-android-normalizer/bin/normalize-figma.mjs \
  --input tools/figma-to-android-normalizer/fixtures/button-node.md \
  --out tools/figma-to-android-normalizer/outputs/button-node \
  --density 2x \
  --target component
```

如果在其他工作目录执行，先定位 skill 目录，并通过 `SKILL_DIR` 传入：

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
node "$SKILL_DIR/tools/figma-to-android-normalizer/bin/normalize-figma.mjs" \
  --input <saved-figma-mcp-output.md> \
  --out <output-directory> \
  --density 2x \
  --target component
```

不要把个人机器上的绝对路径提交到文档、脚本或生成示例中。

## 输出

```text
outputs/button-node/
  normalized-design-model.json
  figma-android-audit.md
```

## 模型契约

输出模型保留 Figma 原始值。单位换算和 Token 匹配在后续阶段完成。

```json
{
  "schemaVersion": 1,
  "source": {
    "url": "...",
    "fileKey": "...",
    "nodeId": "...",
    "figmaFileName": "...",
    "densityPolicy": "2x",
    "target": "component",
    "inputPath": "..."
  },
  "nodes": [
    {
      "id": "1:1580",
      "name": "size=huge, type=default, disabled=no, theme=yellow",
      "type": "COMPONENT",
      "role": "button",
      "componentSetName": "圆形按钮",
      "variant": {
        "size": "huge",
        "type": "default",
        "disabled": "no",
        "theme": "yellow"
      },
      "layout": {},
      "text": {},
      "visual": {},
      "resources": [],
      "interactions": [],
      "children": []
    }
  ],
  "audit": {
    "fieldRefs": [],
    "unknownFields": []
  }
}
```
