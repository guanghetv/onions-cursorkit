# Figma 转 Android Token Matcher

这个工具是洋葱 Figma 转 Android 工作流中的第二个可执行步骤。

它消费 Figma MCP Normalizer 输出的 `normalized-design-model.json`，把归一化后的 Figma 尺寸字段和基础视觉字段匹配到 Android 全局设计 Token。

它是给 Agent 和开发者本地使用的命令行工具，不是 Android 运行时依赖，也不生成 Android XML 或 Kotlin。

## 目标

```text
normalized-design-model.json
  + tokens.json
  -> Figma 转 Android Token Matcher
  -> 仅输出统计摘要
```

## 它做什么

- 加载 `normalized-design-model.json`。
- 加载 Android `tokens.json`。
- 构建默认 Token 和 Pad Token 索引。
- 解析 `{size-120}`、`{color-yellow-50}` 这类 Token alias。
- 把 Token 名转换成 `OITokens` 属性名。
- 在不假设组件语义的前提下，把 Figma 尺寸字段和基础视觉字段匹配到全局 Token。
- 对比 Figma 值和全局 Token 原始值。
- 打印 `match`、`mismatch`、`missing-token`、`not-applicable`、`unsupported` 的统计摘要。

## 它不做什么

- 不调用 Figma MCP。
- 不生成 Android XML 或 Kotlin。
- 不静默决定新的设计规则。
- 不修改 `tokens.json` 或 `OITokens.kt`。
- 不声称视觉已经正确还原。

## 使用方式

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
node "$SKILL_DIR/tools/figma-to-android-token-matcher/bin/match-tokens.mjs" \
  --model "$SKILL_DIR/tools/figma-to-android-normalizer/outputs/button-node/normalized-design-model.json" \
  --tokens <path-to-ycutilview>/app/src/main/assets/ui/tokens.json
```

## 输出

Matcher 不写入 Token 命中文件。Token 匹配结果作为工具链内部中间数据处理；当 Android 输出需要完整匹配结果时，由 Codegen 通过 `--tokens <tokens.json>` 在进程内完成匹配。

## 当前支持字段

当前 Matcher 刻意不做组件推导，只把 Figma 尺寸字段和基础视觉字段映射到全局 `OITokens`。

支持字段：

- `layout.width` -> `size-*`
- `layout.height` -> `size-*`
- `layout.padding.*` -> `spacing-*`
- `layout.gap` -> `spacing-*`
- `text.fontSize` -> `font-size-*`
- `visual.borderRadius` -> `border-radius-*`
- `visual.fills[*]` -> `color-*`
- `visual.strokes[*]` -> `color-*`
- `visual.strokeWeight` -> `border-width-*`
- `text.fontWeight` -> `font-weight-*`
- `text.lineHeight` -> `line-height-*`
- `text.letterSpacing` -> `letter-spacing-*`
- `visual.opacity` -> `opacity-*`

可识别但不自动转换：

- 多层 fills/strokes：单个纯色仍会分别匹配；组合后的视觉策略需要确认。
- 渐变、图片填充或非 hex fill：转换成 Android 前需要确认策略。
- `visual.effects`：阴影/模糊转换成 Android 前需要确认策略。
- `visual.rectangleCornerRadii`：四角分别圆角需要确认 Android shape 策略。

示例：

- `height: 120px` -> `OITokens.size120`
- `padding-right: 80px` -> `OITokens.spacing80`
- `fontSize: 44px` -> `OITokens.fontSize44`
- `borderRadius: 999px` -> `OITokens.borderRadius99`
- `fills: ["#FFD633"]` -> `OITokens.colorYellow50`
- `fontWeight: 800` -> `OITokens.fontWeightBold`

`圆形按钮 -> OITokens.oiButtonSizeHg` 这类组件级映射属于后续阶段，当前 Matcher 默认不使用。
