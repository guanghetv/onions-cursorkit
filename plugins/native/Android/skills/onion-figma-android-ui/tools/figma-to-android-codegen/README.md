# Figma 转 Android Codegen

这个工具是洋葱 Figma 转 Android 工作流中的主要代码生成步骤。

它消费归一化后的设计模型、`tokens.json` 和可选的资源 manifest，在进程内完成 Token 匹配，然后生成共享的 Android UI IR，以及 XML/ViewBinding 和 Compose 输出。它不会直接修改 Android App 源码。

## 当前范围

当前生成器聚焦于根据 Figma 事实生成基础 Android UI。组件级渲染基于 registry，并且刻意保持保守。

输入：

- `normalized-design-model.json`
- `tokens.json`
- 可选 `asset-manifest.json`

输出：

- `android-ui-ir.json`
- `xml/` 下的 XML layout 和 drawable 文件
- 使用 `--mode page` 时，在 `xml/kotlin/` 下可选生成页面级 `BaseActivity` 骨架
- `compose/` 下的 Compose Kotlin 文件

## 它做什么

- 构建共享的 Android UI IR。
- 保留布局策略数据，例如 bounds、z-index、constraints、sizing policy，以及由 gap 推导出的子节点 margin。
- 生成面向 XML/ViewBinding 的 layout、drawable 和 apply-token 代码片段。
- 在 page 模式下生成 `BaseActivity` + ViewBinding 页面骨架。
- 将生成的 XML/drawable 值视为结构和预览兜底；运行时 Token 化的值通过 `onScreenSizeChanged(screenMode)` 触发的 Kotlin 刷新方法使用 `OITokens` 应用。
- 基于同一份 IR 生成 Compose `@Composable` 和 `@Preview` 文件。
- 消费资源导出 manifest，让图片节点引用已导出的资源。
- 对无法安全转换的字段，不静默生成可疑代码。

## 它不做什么

- 不编辑 Android App 文件。
- 不运行 Gradle 或 Android 构建。
- 不调用 Figma MCP。
- 不导出资源；资源导出请先使用 `figma-to-android-asset-exporter`。
- 不静默处理视觉不一致。
- 不声称 UI 已正确还原。

## 使用方式

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
node "$SKILL_DIR/tools/figma-to-android-codegen/bin/generate-android-snippet.mjs" \
  --model "$SKILL_DIR/tools/figma-to-android-normalizer/outputs/button-node/normalized-design-model.json" \
  --tokens "$SKILL_DIR/tokens/tokens.json" \
  --out "$SKILL_DIR/tools/figma-to-android-codegen/outputs/button-node"
```

通用 XML + Compose 生成器：

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
node "$SKILL_DIR/tools/figma-to-android-codegen/bin/generate-android.mjs" \
  --model <normalized-design-model.json> \
  --tokens <tokens.json> \
  --assets <asset-manifest.json> \
  --name FigmaGenerated \
  --class-name FigmaGeneratedActivity \
  --layout-name activity_figma_generated \
  --package com.example \
  --mode page \
  --out <output-directory>
```

`--mode component` 用于片段/组件输出；`--mode page` 用于页面级 Android View 输出。

## 运行时 Token 规则

如果 Figma 字段命中 Android Token，生成的 View 代码必须在 `onScreenSizeChanged(screenMode)` 触发的刷新方法中使用 `OITokens.xxx`，不能把 XML 字面值当成真实来源。

示例：

- `height=120px -> OITokens.size120` 生成 `binding.xxx.customHeight = OITokens.size120`。
- `fontSize=44px -> OITokens.fontSize44` 生成 `binding.xxx.textSize = OITokens.fontSize44`。
- `fills=#FFD633 -> OITokens.colorYellow50` 生成 `GradientDrawable().setColor(OITokens.colorYellow50.toColorInt())`。
- 如果同一语义字段存在响应式 Token，例如 `OITokens.oiSheetIconSize`、`OITokens.oiButtonSizeSm`，直接生成该语义 Token；不要把它拆成 `when(screenMode)`。
- 只有没有统一语义 Token 时，才允许用 `screenMode` 分支组合 `OITokens.size16`、`OITokens.size20`、literal fallback 等基础值。
- 生成 `when(screenMode)` 时必须在分支附近写明原因，例如“没有统一语义 Token，按多份 UI 差异分支”；直接使用语义 Token 时也要注明“已有响应式语义 Token，不要拆 ScreenMode 分支”。
- 同类型、同结构、同语义的重复元素大于 2 个时，页面应生成 `RecyclerView` 结构，并把 `Adapter` / `ViewHolder` 放到单独 Kotlin 文件；Activity/Fragment 只负责设置 `LayoutManager`、绑定 adapter 和下发 `ScreenMode` 参数。
- XML/ViewBinding 布局优先生成 `ConstraintLayout`，页面根容器、卡片、复杂横纵组合和响应式对齐都用约束表达；只有明确简单的一维局部排列才允许使用 `LinearLayout`。
- XML 文字展示控件必须生成 `com.yangcong345.defaulttext.DefaultText`，按钮文字优先 `DefaultButton` 或项目现有 DefaultText 体系组件；目标模块缺少依赖时补 `implementation(libs.defalutText)`。
- XML/ViewBinding 页面点击事件默认生成 `interceptClick`，不要直接生成 `setOnClickListener`；只有连续点击、长按、拖拽/滑动联动或三方 API 强制原生 listener 时才例外。
- Compose 页面输出必须使用 ComposeScaffold `BaseActivity + ComposeContent()`；纯 UI 屏幕适配由 `onScreenSizeChanged(screenMode)` 写入 Activity 本地 Compose state，再传给 Composable。
- Compose 重复元素大于 2 个时生成 `LazyColumn`、`LazyRow`、`LazyVerticalGrid` 等懒列表，不手写重复 Composable；复杂 item 拆成独立 `@Composable` 函数。
- Compose 文本使用目标项目已有 Compose 文本组件、主题 `Typography` 或 Material `Text` + 项目字体/Token 约定；不要把 XML `DefaultText` 搬到 Compose。
- Compose 点击默认使用目标项目已有防抖点击 Modifier/组件；如果项目没有现成封装，codegen 不应自行发明方法，应在输出说明中标记需要用户确认新增路径。

页面复用对应基类已有的 Token / 屏幕变化更新机制：XML/ViewBinding 使用 OM-Scaffold `BaseActivity` / `BaseFragment`，Compose 使用 ComposeScaffold `BaseActivity + ComposeContent()`。Codegen 应调用 `observeScreenSize()`，并重写 `onScreenSizeChanged(screenMode)` 来触发响应式刷新或写入本地 Compose state；不要生成 `onTokensUpdated()`，也不应该额外发明 Pad/Fold 规则。

基准用例校验：

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
node "$SKILL_DIR/tools/figma-to-android-codegen/bin/verify-codegen.mjs"
```

## 验证边界

这个工具只能证明可以从归一化后的 Figma 字段和命中的 Token 生成 Android 源码。视觉正确性仍需要 Android 预览页面、截图对比或人工 UI Review。

在组件展示规则确认前，不要把这个工具作为默认路径。
