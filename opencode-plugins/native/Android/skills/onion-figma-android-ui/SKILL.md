---
name: onion-figma-android-ui
description: 洋葱 Android Figma 转 UI 工作流：读取 Figma MCP 返回、建立字段核对、解析组件集/variant、匹配 tokens.json/OITokens、生成 XML/ViewBinding Android UI。当用户给出 Figma URL/node/MCP 结果，要求 Figma 转 Android UI、Figma 还原、UI Token 映射、OITokens 使用，或希望根据 Figma 生成 Android 页面/组件时使用。
---

# 洋葱 Figma Android UI

## 适用范围

用于把 Figma 设计稿或 Figma MCP 返回结果落到洋葱 Android 工程。当前默认目标是 **XML + ViewBinding + OM-Scaffold**，Compose 只在目标工程已接入 ComposeScaffold 且用户明确要求时使用。

本 skill 不负责生成 `OITokens.kt`。Token 生成在 `ycutilview` 中执行：

```bash
cd <path-to-ycutilview>
node scripts/generate-oi-tokens.mjs
```

本 skill 内置一份 `tokens/tokens.json` 快照，来源为：

```text
/Users/yueshuai/workspace/code/Android/project/ycutilview/app/src/main/assets/ui/tokens.json
```

组内默认运行 Token Matcher 时使用 `$SKILL_DIR/tokens/tokens.json`，避免依赖个人本地仓库路径。上游 token 更新后，需要同步更新这份快照。

## 必读依赖

执行前按需读取：

- 页面/Fragment/Dialog：`onion-scaffold-pages`
- 文本/字体/按钮：`default-text`
- 图片/封面/头像：`onion-image-loader`
- Compose 页面：`onion-compose-scaffold`
- 详细 Figma 映射规则：读取同目录 [reference.md](reference.md)

## 可调用工具

当已有 Figma MCP 返回内容并保存成本地文件时，优先调用本 skill 附带的归一化工具，把 MCP 原始内容整理成稳定中间模型：

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
node "$SKILL_DIR/tools/figma-to-android-normalizer/bin/normalize-figma.mjs" \
  --input <saved-figma-mcp-output.md> \
  --out <output-directory> \
  --density 2x \
  --target component
```

Agent 调用时应先定位当前 skill 所在目录，再以 `SKILL_DIR` 方式拼接工具路径；不要把个人机器上的绝对路径写入命令或文档。

该工具只输出 `normalized-design-model.json` 和 `figma-android-audit.md`，不做 Token 匹配，不生成 Android 代码，不决定组件在 Android 上如何展示。

归一化完成后，调用 Token Matcher，把结构化 Figma 尺寸和基础视觉字段匹配到 `tokens.json` / `OITokens` 的全局 Token：

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
node "$SKILL_DIR/tools/figma-to-android-token-matcher/bin/match-tokens.mjs" \
  --model <normalized-design-model.json> \
  --tokens "$SKILL_DIR/tokens/tokens.json"
```

Token Matcher 只用于本地诊断，打印匹配统计。当前默认只做 Figma 基础字段到全局 `OITokens` 的匹配，例如 `height=120px -> OITokens.size120`、`padding=80px -> OITokens.spacing80`、`fontSize=44px -> OITokens.fontSize44`、`fills=#FFD633 -> OITokens.colorYellow50`、`fontWeight=800 -> OITokens.fontWeightBold`。它不做组件语义推导，不生成 Android 代码，也不证明 UI 视觉正确。

如 Figma 节点包含图片、SVG、图标等资源，先调用 Asset Exporter 直接导出到 Android 资源目录，并生成 `asset-manifest.json`。团队切图约定：**所有切图资源统一导出 2 倍 PNG，并写入 `res/drawable-xxhdpi`**；不要把原始 SVG 直接放进 Android `res/drawable`：

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
FIGMA_TOKEN=<figma-token> node "$SKILL_DIR/tools/figma-to-android-asset-exporter/bin/export-assets.mjs" \
  --model <normalized-design-model.json> \
  --out <android-module>/src/main
```

当需要从已匹配的 Token 结果生成 Android UI 时，调用通用 Codegen。它会先生成共享 `android-ui-ir.json`，再分别生成 XML/ViewBinding 与 Compose 输出：

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
node "$SKILL_DIR/tools/figma-to-android-codegen/bin/generate-android.mjs" \
  --model <normalized-design-model.json> \
  --tokens "$SKILL_DIR/tokens/tokens.json" \
  --assets <asset-manifest.json> \
  --name FigmaGenerated \
  --class-name FigmaGeneratedActivity \
  --layout-name activity_figma_generated \
  --package <android-package-name> \
  --mode page \
  --out <output-directory>
```

`--mode component` 用于组件/片段输出；`--mode page` 会额外生成 `BaseActivity + ViewBinding + observeScreenSize + onScreenSizeChanged(screenMode)` 页面骨架。XML/drawable 中的字面值只作为结构和预览兜底；凡是命中 Token 的 Figma 字段，运行时必须在 `onScreenSizeChanged(screenMode)` 中使用 `OITokens.xxx` 或按 `screenMode` 派生布局。旧的 `generate-android-snippet.mjs` 只保留作按钮 snippet 兼容入口。新流程以 `generate-android.mjs` 为主；组件级 `oi-button-*` 等语义 Token 映射仍需要组件展示规则确认后再启用。

## 工作流

1. **确认输入**：Figma URL、fileKey、nodeId、目标是页面/组件/片段、目标技术栈。
2. **读取 MCP schema**：调用任何 Figma MCP tool 前，先读 tool descriptor；缺 schema 或读取失败时停止说明。
3. **读取 Figma 数据**：获取节点结构、组件集/variant、layout、text、fills、strokes、radius、effects、opacity、imageRef。
4. **归一化 MCP 数据**：若已有 MCP 返回文件，先调用 `tools/figma-to-android-normalizer` 生成 `normalized-design-model.json` 和初始 audit。
5. **识别多 UI 文件的屏幕类型**：如果 UI 提供多个设计文件、截图、Figma 链接或设计节点，先列出每份 UI 的来源、画布宽高、比例、文件名/页面名/节点名和设备提示，再判断它们分别对应普通小屏、折叠屏、Pad 小屏或 Pad 中/大屏；`SM` / `FOLD` / `PAD` 只是归类结果，不是假设设计源数据一定直接提供这些标记。
6. **建立字段核对**：确认输入、元素清单、七类字段、资源、交互、Token 命中、多 UI 文件归类和同位置元素差异；没有完成关键字段核对不生成 UI。
7. **解析组件语义**：优先识别组件集和 variant，例如 `圆形按钮` + `size=medium,type=default,theme=yellow`。
8. **匹配 Token**：优先调用 `tools/figma-to-android-token-matcher`；当前只把 Figma 返回的尺寸和基础视觉字段匹配到全局 `OITokens`，不做组件级推导；未命中、不一致或暂不支持的复杂视觉不要静默硬编码，无法安全处理时先停下来确认。
9. **导出资源**：如存在图片/SVG/图标节点，调用 `tools/figma-to-android-asset-exporter` 生成 Android `res/drawable-xxhdpi` 2 倍 PNG 切图资源和 `asset-manifest.json`。
10. **生成 Android UI**：调用 `tools/figma-to-android-codegen/bin/generate-android.mjs`，从同一份 Android UI IR 同时生成 XML/ViewBinding 与 Compose 输出；页面模式生成 `BaseActivity + ViewBinding + observeScreenSize + onScreenSizeChanged(screenMode)`；若多份 UI 中同一位置/同一语义元素的同一字段在不同屏幕类型下不同，必须生成或手写 `adapterScreenMode(screenMode)` / Compose 响应式分支。XML 布局优先 `ConstraintLayout`，文字必须使用 `DefaultText` / `DefaultButton`；Compose 布局使用 `ScreenMode` 派生状态，重复元素用 Lazy 列表，文本和点击遵循项目 Compose 组件约定。
11. **处理交互**：业务行为只暴露 callback/state；Lottie 未确认依赖时只保留占位。
12. **验证**：至少做 L1 字段核对；移动端任务不主动跑完整 Gradle build 或下载依赖；可用 IDE diagnostics 做语法检查。

## 生成铁律

- MCP 返回的是设计证据，不是 Android 代码；不要把 React/Tailwind/CSS 参考输出直接翻译成 Android。
- 组件集和 variant 优先于裸数值；例如 `圆形按钮 + size=medium` 优先映射到 `OITokens.oiButtonSizeMd`，再用 `height=56px` 校验。
- `tokens.json` 不在业务工程运行时读取；业务代码只使用 `OITokens.xxx`。
- 跨屏幕差异先查语义响应式 Token，例如 `OITokens.oiSheetIconSize`、`OITokens.oiButtonSizeSm`；语义 Token 存在时直接使用它，不能再拆成 `when(screenMode)`。只有没有语义 Token、但各屏值能命中基础 Token 或 literal fallback 时，才使用 `screenMode` 分支组合这些值。
- XML/ViewBinding 多屏字段适配直接写在 `onScreenSizeChanged(screenMode)` 中，用局部 `when (screenMode)` 表达差异；Compose 多屏字段由 Activity 本地 `screenMode` state 传入 Composable 后派生。不要抽成 `ResponsiveConfig`、`getResponsiveConfig(...)`、`applyResponsiveConfig(...)` 这类整包配置入口。
- 多屏适配代码必须加贴近逻辑的注释：用 `when (screenMode)` 的地方说明“没有统一语义 Token，只能按设计稿差异分支”；直接用 `OITokens.oiXxx` 的地方说明“已有响应式语义 Token，不要拆 ScreenMode 分支”。注释要贴在具体字段或分支旁边，不能只在方法注释里笼统说明。
- XML/ViewBinding 中同类型、同结构、同语义的重复元素大于 2 个时，必须抽成 `RecyclerView`；不要用 `mutableListOf<ViewBinding>()` 手动 addView，也不要用 `GridLayout` / `LinearLayout` 堆静态子 View。对应 `Adapter` / `ViewHolder` 必须单独建 Kotlin 文件，页面只保留列表初始化、`GridLayoutManager`/`LayoutManager` 设置和 `ScreenMode` 参数下发。
- XML/ViewBinding 布局优先使用 `androidx.constraintlayout.widget.ConstraintLayout`，页面根容器、卡片、复杂横纵组合和需要对齐/居中/覆盖的结构都先用约束表达；只有非常简单且确定的一维局部排列才允许使用 `LinearLayout`。
- XML 中所有文字展示控件必须使用 `com.yangcong345.defaulttext.DefaultText`，按钮文字优先使用 `DefaultButton` 或项目现有 DefaultText 体系组件；不要直接生成普通 `TextView` / `Button`。目标模块缺少依赖时，只给当前模块补 `implementation(libs.defalutText)`。
- XML/ViewBinding 页面点击事件默认使用 `interceptClick` 防快速重复点击；不要直接生成 `setOnClickListener`。只有连续点击、长按、拖拽/滑动联动或三方 API 强制原生 listener 时，才允许例外并在代码旁说明原因。
- Figma 生成页面默认做沉浸式状态栏：Activity 初始化时调用 `NotchModeUtil.setNotchMode(activity)`、透明状态栏能力和 `WindowInsertHelper.setInvadeSystemBar(window, invadeStatusBar = true, invadeNavigationBar = false)`；背景和页面根节点允许侵入状态栏，但顶部标题栏、返回按钮等可交互内容必须参考 `UserInfoActivity` 使用 `WindowInsets.statusBars.asPaddingValues().calculateTopPadding()` 避让真实系统时间和图标。不要给整页根节点统一加顶部空白 padding，也不要让标题栏内容与状态栏重叠。
- Figma 中的系统状态栏占位（时间、电量、Wi-Fi、信号等）只作为设计参考，不生成 Android View / Composable；真实系统状态由系统绘制。不要把 `12:30`、电量图标或状态栏 SVG 当成页面内容生成。
- Figma 中的返回、关闭、箭头、设置等图标节点必须按资源处理：优先导出 2 倍 PNG 到 `drawable-xxhdpi` 并用 `ImageView` / Compose `Image` 渲染；不要用 `‹`、`×`、`>` 这类文字字符伪造图标。只有设计稿明确是文字按钮时才生成 Text。
- Compose 页面必须继承 ComposeScaffold 的 `BaseActivity` 并实现 `ComposeContent()`；纯 UI 屏幕适配由子类 `onScreenSizeChanged(screenMode)` 先调用 `super` 后写入 Activity 本地 Compose state，再作为参数传入 Composable，不默认放进 ViewModel。
- Compose 重复元素大于 2 个时必须使用 `LazyColumn`、`LazyRow`、`LazyVerticalGrid` 等懒列表；不要手写多个重复 Composable。复杂 item 拆成独立 `@Composable` 函数，需要新增跨文件复用方法或公共 Modifier 时先向用户确认路径。
- Compose 文本不使用 XML 的 `DefaultText`；优先使用项目已有 Compose 文本组件、主题 `Typography` 或 Material `Text` + 项目字体/Token 约定。目标项目没有统一 Compose 文本约定时，先停下来确认。
- Compose 点击默认需要防快速重复点击；优先使用目标项目已有 Compose 防抖点击 Modifier/组件。若项目没有现成封装，必须先向用户确认新增方法路径和命名，不自行创建。
- 命中 Token 的字段必须在 `onScreenSizeChanged(screenMode)` 承接的 UI 刷新中应用，例如高度、字号、文字色、背景色、圆角、描边、padding；不要生成或依赖 `onTokensUpdated()`，ComposeScaffold 的基类只负责在 `onScreenSizeChanged(screenMode)` 中更新 `OITokens`；不要只写 XML 静态 dp/sp/color。
- 多个 UI 文件中同一位置/同一语义元素的宽高、margin、padding、gap、字号、最大宽度等字段只要跨屏幕类型发生差异，就必须进入响应式字段矩阵，并在 Android 中通过 `ScreenMode` 分支适配；不要只取其中一份 UI 的值硬编码到 XML。
- `observeScreenSize()` 会立即触发一次 `onScreenSizeChanged(screenMode)`，并在后续屏幕变化时继续回调；调用它之后不要再手动调用 `adapterScreenMode(...)`、`applyResponsiveConfig(...)`、`onTokensUpdated()` 或同类刷新方法，避免同一轮初始化重复适配。
- Figma 2x 数值到 Android 默认除以 2；若尺寸字段未命中 Token，可直接使用 `Figma value / 2` 作为 dp/sp literal fallback，不能假装成 `OITokens`；非尺寸类未命中或不支持字段不要静默硬编码，无法安全处理时先停下来确认。
- 切图资源必须按 2 倍图导出，统一放到 `res/drawable-xxhdpi`；代码生成的 shape XML 仍可放在 `res/drawable`，它不属于切图资源。
- 尺寸类未命中可按 2x 兜底落代码；非尺寸类不能静默硬编码。
- 生成页面时保持项目架构：XML/ViewBinding 使用 OM-Scaffold `BaseActivity` / `BaseFragment`；Compose 使用 ComposeScaffold `BaseActivity + ComposeContent()`；两者都通过 `observeScreenSize()` / `onScreenSizeChanged(screenMode)` 承接屏幕适配。

## 停下来问用户

- Figma frame 不是 750px 2x 基准，且用户未确认换算策略。
- 只给截图，没有 Figma 节点数据。
- 需要响应式/Pad/横屏，但只给了单个断点且不能合理推断。
- 多个 UI 文件无法判断分别对应什么屏幕类型，或看起来不是同一个页面。
- 同一位置元素无法通过名称、组件语义、层级位置、文案、相对位置或资源引用稳定匹配。
- 同一屏幕类型出现多份互相冲突的设计，或 Pad 是否需要细分 `PAD_SM` / `PAD_MD` / `PAD_LG` 无法从设计尺寸判断。
- 组件集或 variant 命名无法识别，且无法通过实际尺寸/颜色命中 Token。
- 需要新增依赖、运行完整构建、下载资源或修改公共 Token。

## 输出要求

每次实现或方案说明必须包含：

- 使用的 Figma 输入和 MCP 通道。
- 命中的关键 Token，例如 `OITokens.oiButtonSizeMd`。
- 生成/修改的 Android 文件。
- L1/L2/L3 最高验证级别。
- 剩余差异和原因。
