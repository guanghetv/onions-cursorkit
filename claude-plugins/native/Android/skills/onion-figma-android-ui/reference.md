# Figma 转 Android 映射参考

## 1. 数据角色

| 对象 | 角色 | 说明 |
|---|---|---|
| Figma MCP 返回 | 设计证据 | 节点结构、layout、text、fills、effects、组件集、variant、imageRef。 |
| `tokens.json` | Token 元数据 | 源文件在 `ycutilview/app/src/main/assets/ui/tokens.json`；Skill 内置快照在 `tokens/tokens.json`，供工具链默认使用。 |
| `OITokens.kt` | Android 运行时入口 | 由 `node scripts/generate-oi-tokens.mjs` 生成。业务代码只消费 `OITokens`。 |
| 组件映射规则 | Agent 决策层 | 把 Figma 组件语义和实际字段映射到 `OITokens.xxx` 与 Android 组件。 |

## 2. MCP 字段审计

Figma MCP 返回后先建立审计表，不要直接写 Android 代码。

必须提取：

| 类别 | 字段 |
|---|---|
| 输入 | fileKey、nodeId、Frame 名称、Frame 尺寸、截图来源、MCP 通道。 |
| 节点 | id、name、type、parent、children、layer order。 |
| 布局 | x/y、width/height、mode、padding、gap、alignItems、justifyContent、sizing、constraints。 |
| 文本 | text、fontFamily、fontStyle、fontWeight、fontSize、lineHeight、letterSpacing、alignment。 |
| 视觉 | fills、strokes、strokeWeight、strokeAlign、borderRadius、effects、opacity、blendMode。 |
| 资源 | imageRef、IMAGE/IMAGE-SVG/SLICE、图标命名、Lottie 命名。 |
| 组件 | COMPONENT_SET、COMPONENT、INSTANCE、componentSetId、variant name。 |

### 2.1 Framelink MCP 常见返回形态

当前测试过的 Framelink MCP 返回大致包含这些块：

```text
NAME: "C端基础组件4.0.0"

GLOBAL_VARS:
fill_xxx:
  - "#FFD633"
style_xxx:
  fontFamily: Alibaba PuHuiTi 2.0
  fontWeight: 800
  fontSize: 44
layout_xxx:
  mode: row
  padding: 0px 64px
  gap: 10px
  dimensions:
    height: 96

ELEMENTS:
EL-xxx:
  type: TEXT
  text: 文案
  textStyle: style_xxx
  fills: fill_xxx

COMPONENTS:
506:1049:
  name: size=huge, type=default, disabled=no, theme=yellow, ShowArrow=no, icon=no
  componentSetId: 506:1048

[COMPONENT_SET] "圆形按钮" #506:1048 ...
  [COMPONENT] "size=huge, type=default, disabled=no, theme=yellow..." #506:1049 layout=...
```

处理规则：

- `GLOBAL_VARS` 是样式变量池，元素通常通过 `layout_xxx`、`style_xxx`、`fill_xxx` 间接引用。
- `ELEMENTS` 是节点清单，用于还原结构和叶子内容。
- `COMPONENTS` / `[COMPONENT_SET]` 用于识别组件语义和 variant。
- 读取时要把引用展开成“节点最终字段”，例如 `EL-xxx.textStyle -> style_xxx.fontSize`。

### 2.2 字段展开后的统一节点模型

进入 Android 映射前，先把 MCP 数据归一成统一模型：

```json
{
  "id": "506:1049",
  "name": "size=medium, type=default, disabled=no, theme=yellow, ShowArrow=no, icon=no",
  "type": "COMPONENT",
  "componentSetName": "圆形按钮",
  "variant": {
    "size": "medium",
    "type": "default",
    "disabled": "no",
    "theme": "yellow",
    "ShowArrow": "no",
    "icon": "no"
  },
  "layout": {
    "mode": "row",
    "width": null,
    "height": 56,
    "padding": "0px 28px",
    "gap": 10,
    "horizontalSizing": "hug",
    "verticalSizing": "fixed"
  },
  "text": {
    "characters": "文案",
    "fontFamily": "Alibaba PuHuiTi 2.0",
    "fontWeight": 500,
    "fontSize": 24,
    "lineHeight": null
  },
  "visual": {
    "fills": ["#FFD633"],
    "strokes": [],
    "borderRadius": "999px",
    "effects": []
  }
}
```

这个统一模型可以存在于 audit 中，不一定要落成正式 JSON 文件。

### 2.3 多 UI 文件与 ScreenMode 映射

当 UI 提供多个设计文件、截图、Figma 链接或设计节点时，先把它们当作同一页面的多屏幕候选输入处理。不要假设设计源数据一定直接标好了 `SM` / `FOLD` / `PAD`；这些名称是 Agent 根据画布尺寸、宽高比例、文件名/页面名/节点名、设备提示和页面结构判断后的归类结果。

先为每份 UI 建立输入清单：

```text
source: ui-pad.png / Figma node 123:456 / 设计文件链接
canvas: 2048 x 1536
ratio: 4:3
nameHint: Pad
deviceHint: 平板
classifiedAs: PAD_MD
confidence: high
```

常见归类结果按以下规则映射：

| 归类结果 | Android 屏幕模式 | 说明 |
|---|---|---|
| `SM` | `ScreenMode.SM` | 普通小屏或默认竖屏版本。 |
| `FOLD` | `ScreenMode.FOLD` | 折叠屏、横屏或高度较小且宽大于高的版本。 |
| `FLOD` | `ScreenMode.FOLD` | 兼容 UI 文件名或口头描述中的常见拼写误差；生成代码和文档时统一写 `FOLD`。 |
| `PAD_SM` | `ScreenMode.PAD_SM` | Pad 小尺寸分档。 |
| `PAD_MD` | `ScreenMode.PAD_MD` | Pad 中尺寸分档。 |
| `PAD_LG` | `ScreenMode.PAD_LG` | Pad 大尺寸分档。 |
| `PAD` | Pad 统一策略 | 如果多份 UI 无法继续细分 Pad 档位，先按统一 Pad 策略处理；需要区分三档时停下来确认。 |

处理多个 UI 文件时，不要直接选择某一份 UI 生成所有屏幕的布局。先按节点名称、组件语义、图层层级、相对位置、文案和资源引用建立同一位置元素映射，再输出响应式字段矩阵：

```text
element: contentPanel
matchedBy: name + relativePosition + textContext
field: maxWidth
SM: 327dp
FOLD: 327dp
PAD_SM: 327dp
PAD_MD: 490dp
PAD_LG: 490dp
android: adapterScreenMode(screenMode) 中设置 setMatchConstraintMaxWidth(...)
```

必须进入矩阵的字段：

- 布局：width、height、maxWidth、maxHeight、margin、padding、gap、bias、ratio。
- 文本：fontSize、lineHeight、maxLines、gravity/alignment。
- 容器：排列方向、列数、按钮方向、内容区域最大宽高。
- 资源：不同屏幕使用不同切图或不同裁剪策略时，记录资源差异。

字段落地规则：

1. 各屏幕值相同：按普通 Token / literal fallback 生成，不需要额外响应式分支。
2. 各屏幕值不同：先查是否存在同一语义的响应式 Token；如果存在，直接使用该 Token，不写 `ScreenMode` 分支。
3. 没有语义 Token 时，XML/ViewBinding 使用 `ScreenMode` 分支组合基础 Token 或 literal fallback；Compose 使用 `screenMode` 派生布局状态；Dialog 使用 `onScreenModeChange(screenMode)`。
4. 同一位置元素无法跨多个 UI 文件稳定匹配：停止生成，先让用户确认元素对应关系。

Token 判断顺序：

```kotlin
// 语义 Token 已经封装屏幕差异时，直接使用。
val iconSize = OITokens.oiSheetIconSize

// 没有统一语义 Token 时，才按屏幕分支组合基础 Token。
val iconSize = when (screenMode) {
    ScreenMode.FOLD -> OITokens.size16
    ScreenMode.SM -> OITokens.size20
    else -> OITokens.size24
}
```

优先级固定为：组件/角色语义 Token > 基础值 Token > literal fallback。不能因为多屏值不同，就绕过已经存在的 `OITokens.oiXxx` 语义 Token。

多屏字段应直接在 `onScreenSizeChanged(screenMode)` 中局部处理。每个字段先判断是否可用语义 Token；没有语义 Token 的字段再用 `when (screenMode)`。不要把整页差异抽成 `ResponsiveConfig`、`getResponsiveConfig(...)` 或 `applyResponsiveConfig(...)`，否则容易绕过响应式 Token。

生成代码时要把注释放在具体判断旁边，说明分支存在的原因：

```kotlin
override fun onScreenSizeChanged(screenMode: ScreenMode) {
    super.onScreenSizeChanged(screenMode)

    // 页面容器没有统一语义 Token，按多份 UI 的屏幕类型差异直接落 ScreenMode 分支。
    val horizontalPadding = when (screenMode) {
        ScreenMode.PAD_SM, ScreenMode.PAD_MD, ScreenMode.PAD_LG -> OITokens.spacing24
        else -> OITokens.spacing16
    }

    // 圆形按钮已有响应式语义 Token，直接使用 oiButton*，不要再拆 ScreenMode 分支。
    binding.btnEnterStudy.customHeight = OITokens.oiButtonSizeSm
}
```

不要只写“处理屏幕适配”这类泛注释；要明确字段为什么走 `when (screenMode)`，或为什么直接使用语义 Token。

必须停下来确认的情况：

- 多个 UI 文件无法判断分别对应什么屏幕类型。
- 多个 UI 文件看起来不是同一个页面，而是不同页面。
- 同一位置元素无法稳定对应，或同一屏幕类型出现多份互相冲突的设计。
- Pad 是否需要细分 `PAD_SM` / `PAD_MD` / `PAD_LG` 无法从设计尺寸和命名判断。

XML/ViewBinding 页面推荐结构：

```kotlin
override fun onCreate(savedInstanceState: Bundle?) {
    super.onCreate(savedInstanceState)
    setContentView(binding.root)
    observeScreenSize()
}

override fun onScreenSizeChanged(screenMode: ScreenMode) {
    super.onScreenSizeChanged(screenMode)
    adapterScreenMode(screenMode)
}

private fun adapterScreenMode(screenMode: ScreenMode) {
    val maxWidth = if (screenMode == ScreenMode.FOLD || screenMode == ScreenMode.SM || screenMode == ScreenMode.PAD_SM) {
        327
    } else {
        490
    }
    binding.contentPanel.setMatchConstraintMaxWidth(maxWidth.toPx())
}
```

这个方法只处理布局差异，不要把纯 UI 适配绕到 ViewModel。`ConstraintLayout` 子 View 可以使用 `setMatchConstraintMaxWidth()`、`setMatchConstraintMaxHeight()`、`updateLayoutParams` 和 `toPx()`；调用前确认父布局类型符合工具方法要求。

`observeScreenSize()` 内部会立即调用一次 `onScreenSizeChanged(screenMode)`。因此在 `onCreate()` 中调用 `observeScreenSize()` 后，不要再手动调用 `adapterScreenMode(...)`、`applyResponsiveConfig(...)` 或类似刷新方法；初始化和后续变化都收口到 `onScreenSizeChanged(screenMode)`。

Dialog 推荐结构：

```kotlin
override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
    startScreenListener()
    super.onViewCreated(view, savedInstanceState)
}

override fun onScreenModeChange(screenMode: ScreenMode) {
    super.onScreenModeChange(screenMode)
    adapterScreenMode(screenMode)
}
```

如果是 `BaseFullScreenDialog`，优先参考示例工程中 `OperationBaseDialog.changeBaseView()` 的策略：`FOLD`、`SM`、`PAD_SM` 使用较小最大宽度，其他 Pad / 大屏使用较大最大宽度。

Compose 页面推荐把 `screenMode` 作为 UI 输入：

```kotlin
override fun onScreenSizeChanged(screenMode: ScreenMode) {
    super.onScreenSizeChanged(screenMode)
    this.screenMode = screenMode
}

@Composable
fun PageContent(screenMode: ScreenMode) {
    val maxWidth = if (screenMode == ScreenMode.FOLD || screenMode == ScreenMode.SM || screenMode == ScreenMode.PAD_SM) {
        327.dp
    } else {
        490.dp
    }
    // 使用 maxWidth 派生布局，不要只按 orientation 判断。
}
```

Compose 中只有当屏幕模式影响业务状态或跨组件共享时，才把它放进 ViewModel；纯布局输入可以由 Activity 本地 state 传给 Composable。

Compose 生成规则：

- 页面使用 ComposeScaffold 的 `BaseActivity + ComposeContent()`；不要手动 `setContent`，不要生成 XML/ViewBinding 结构。
- 纯 UI 适配由 Activity 的 `onScreenSizeChanged(screenMode)` 写入本地 Compose state，并作为参数传给 Composable；不要默认把 `screenMode` 放进 ViewModel。
- 多屏差异优先查语义响应式 Token；没有语义 Token 时，在 Composable 内按字段用 `screenMode` 派生尺寸、间距、列数、最大宽度等值，并在具体字段旁写明原因。
- 同类型、同结构、同语义的重复元素大于 2 个时，使用 `LazyColumn`、`LazyRow`、`LazyVerticalGrid` 等懒列表；不要手写多个重复 Composable。复杂 item 拆成独立 `@Composable` 函数，需要新增跨文件复用方法或公共 Modifier 时先向用户确认路径。
- Compose 文本不使用 XML 的 `DefaultText`；优先使用项目已有 Compose 文本组件、主题 `Typography` 或 Material `Text` + 项目字体/Token 约定。目标项目没有统一 Compose 文本约定时，先停下来确认。
- Compose 点击默认需要防快速重复点击；优先使用目标项目已有 Compose 防抖点击 Modifier/组件。若项目没有现成封装，必须先向用户确认新增方法路径和命名，不自行创建。

## 3. Variant 解析

Figma 组件常见名称：

```text
size=medium, type=default, disabled=no, theme=yellow, ShowArrow=no, icon=no
```

解析规则：

1. 按 `,` 分段。
2. 每段按 `=` 拆成 key/value。
3. trim 空格，保留原始 key 大小写。
4. 输出结构化属性：

```json
{
  "size": "medium",
  "type": "default",
  "disabled": "no",
  "theme": "yellow",
  "ShowArrow": "no",
  "icon": "no"
}
```

如果 variant 缺字段，使用 Figma 实际 layout/fill/text 值辅助判断。

## 4. Token 命中顺序

1. 组件语义命中：组件集 + variant 直接映射到组件 Token。
2. Token 名命中：Figma 变量名或 style 名与 `tokens.json` 一致。
3. 值反查命中：Figma 值与 token 值一致，例如 `#FFD633` -> `colorYellow50`。
4. 原始值兜底：尺寸类字段未命中 Token 时，按 2x 除以 2 转 dp/sp 作为 literal fallback。

命中后必须做反向校验：

```text
Figma field -> token name -> OITokens property -> Android implemented value
```

### 4.0 可执行基础字段 Token Matcher

当已有 `normalized-design-model.json` 时，优先调用本 skill 附带的 Token Matcher：

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
node "$SKILL_DIR/tools/figma-to-android-token-matcher/bin/match-tokens.mjs" \
  --model <normalized-design-model.json> \
  --tokens "$SKILL_DIR/tokens/tokens.json"
```

输出：仅打印匹配统计摘要。Token 匹配结果是工具链内部中间数据；需要生成 Android UI 时，由 Codegen 使用同一份 `tokens.json` 在进程内完成匹配。

现阶段该 matcher 只做 Figma 尺寸和基础视觉字段到全局 `OITokens` 的匹配，不做组件语义推导。

支持字段：

- `layout.width` / `layout.height` -> `size-*`
- `layout.padding.*` / `layout.gap` -> `spacing-*`
- `text.fontSize` -> `font-size-*`
- `visual.borderRadius` -> `border-radius-*`
- `visual.fills[*]` / `visual.strokes[*]` -> `color-*`
- `visual.strokeWeight` -> `border-width-*`
- `text.fontWeight` -> `font-weight-*`
- `text.lineHeight` -> `line-height-*`
- `text.letterSpacing` -> `letter-spacing-*`
- `visual.opacity` -> `opacity-*`

暂不自动转换：

- 多层 fills/strokes：单个纯色仍分别匹配；整体效果需要确认 Android 表达方式。
- 渐变、图片填充、非 hex fill：需要确认资源、渐变或颜色策略。
- `visual.effects`：阴影/模糊需要确认 Android 表达方式。
- `visual.rectangleCornerRadii`：四角分别圆角需要确认 Android shape 策略。

示例：

```text
height: 120px -> size-120 -> OITokens.size120
padding-right: 80px -> spacing-80 -> OITokens.spacing80
fontSize: 44px -> font-size-44 -> OITokens.fontSize44
borderRadius: 999px -> border-radius-99 -> OITokens.borderRadius99
fills: ["#FFD633"] -> color-yellow-50 -> OITokens.colorYellow50
fontWeight: 800 -> font-weight-bold -> OITokens.fontWeightBold
```

如果 `gap=10px` 这类尺寸值在全局 Token 中不存在，不能推断到某个组件 Token；生成代码时可按 `10px / 2 = 5dp` 使用 literal fallback。非尺寸类未命中或暂不支持字段不要静默硬编码，无法安全处理时先停下来确认。视觉正确性仍需要后续 codegen 和截图/人工 UI 验证。

### 4.1 命中算法

推荐按以下伪代码执行：

```text
for each normalizedNode:
  if node.componentSetName is known:
    tokenMatches += matchComponentVariant(node.componentSetName, node.variant)

  for each visual/layout/text field not covered by component match:
    tokenMatches += matchByTokenName(field.variableName or styleName)
    tokenMatches += matchByValue(field.value)

  for each field still not covered:
    rawFallbacks += convert2xToAndroid(field.value)
```

尺寸类 `missing-token` 的代码落地规则：

- `sizing` / `spacing` / `borderRadius` / `borderWidth`：使用 `Figma px / 2` 作为 dp literal fallback。
- `fontSizes`：使用 `Figma px / 2` 作为 sp literal fallback。
- literal fallback 不要写成 `OITokens.xxx`；非尺寸类风险不要静默硬编码。
- 非尺寸类字段，例如未知颜色、图片填充、渐变、阴影、复杂字体样式，不能套用该规则静默硬编码。

### 4.2 Token 名到 Kotlin 名

| Token 名 | Kotlin |
|---|---|
| `color-yellow-50` | `OITokens.colorYellow50` |
| `oi-button-size-md` | `OITokens.oiButtonSizeMd` |
| `oi-button-color-bg-yellow` | `OITokens.oiButtonColorBgYellow` |
| `oi-sheet-header-height` | `OITokens.oiSheetHeaderHeight` |

转换规则：kebab-case 转 lowerCamelCase，并加 `OITokens.` 前缀。

### 4.3 值反查

当 Figma 没返回 token 名时，用值反查：

| Figma 值 | 反查 Token | Android |
|---|---|---|
| `#FFD633` | `color-yellow-50` 或 `oi-button-color-bg-yellow` | `OITokens.colorYellow50` / `OITokens.oiButtonColorBgYellow` |
| `#2E2E3A` | `color-gray-50` | `OITokens.colorGray50` |
| `56px` button height | `oi-button-size-md` | `OITokens.oiButtonSizeMd` |
| `999px` button radius | `oi-button-radius` | `OITokens.oiButtonRadius` |

反查要结合语义。`56px` 可能是按钮高度，也可能是普通图层高度；只有在组件集/节点角色能证明它是按钮时，才映射 `oi-button-size-md`。

## 5. 单位规则

| Figma / token 值 | Android |
|---|---|
| 750px 宽设计稿 | 375dp 基准，数值默认除以 2。 |
| sizing / spacing / radius / borderWidth | dp |
| fontSizes | sp |
| lineHeights / opacity | Float 比例 |
| 0px | 0 |
| 999px | 胶囊圆角语义；优先组件层按高度半径处理，Token 层可保留大值。 |

## 6. 圆形按钮映射

组件集：`圆形按钮`

### 6.1 size

| Figma variant | Token | Android |
|---|---|---|
| `size=small` | `oi-button-size-sm` | `OITokens.oiButtonSizeSm` |
| `size=medium` | `oi-button-size-md` | `OITokens.oiButtonSizeMd` |
| `size=large` | `oi-button-size-lg` | `OITokens.oiButtonSizeLg` |
| `size=huge` | `oi-button-size-hg` | `OITokens.oiButtonSizeHg` |

同一 size 还映射：

| 属性 | small | medium | large | huge |
|---|---|---|---|---|
| 字号 | `oiButtonFontSizeSm` | `oiButtonFontSizeMd` | `oiButtonFontSizeLg` | `oiButtonFontSizeHg` |
| 水平 padding | `oiButtonPaddingXSm` | `oiButtonPaddingXMd` | `oiButtonPaddingXLg` | `oiButtonPaddingXHg` |
| 图标尺寸 | `oiButtonIconSizeSm` | `oiButtonIconSizeMd` | `oiButtonIconSizeLg` | `oiButtonIconSizeHg` |
| 图标间距 | `oiButtonIconGapSm` | `oiButtonIconGapMd` | `oiButtonIconGapLg` | `oiButtonIconGapHg` |

### 6.2 theme/type/disabled

| Figma 条件 | Android Token |
|---|---|
| `theme=yellow` + `type=default` | `OITokens.oiButtonColorBgYellow` |
| `theme=dark` + `type=default` | `OITokens.oiButtonColorBgDark` |
| `theme=white` + `type=default` | `OITokens.oiButtonColorBgWhite` |
| `disabled=yes` | `OITokens.oiButtonColorBgDisabled` |
| yellow / white 主题文字 | `OITokens.oiButtonColorTextDark` |
| dark 主题文字 | `OITokens.oiButtonColorTextLight` |
| `type=hollow` 边框 | `OITokens.oiButtonColorBorder` |
| 胶囊圆角 | `OITokens.oiButtonRadius` 或组件层 height / 2 |

### 6.3 示例

Figma MCP 证据：

```text
COMPONENT_SET: 圆形按钮
COMPONENT: size=medium, type=default, disabled=no, theme=yellow, ShowArrow=no, icon=no
layout.dimensions.height: 56px
fills: #FFD633
borderRadius: 999px
```

Android 命中：

```kotlin
button.customHeight = OITokens.oiButtonSizeMd
button.textSize = OITokens.oiButtonFontSizeMd
button.setPadding(
    OITokens.oiButtonPaddingXMd.toPx().toInt(),
    0,
    OITokens.oiButtonPaddingXMd.toPx().toInt(),
    0
)
button.setTextColor(OITokens.oiButtonColorTextDark.toColorInt())
```

校验：

```text
Figma height 56px -> token {size-56} -> Android 28dp -> OITokens.oiButtonSizeMd
```

### 6.4 XML 输出模板

如果目标模块已接入 `default-text`，按钮优先考虑 `DefaultButton` 或周边项目按钮组件：

```xml
<com.yangcong345.defaulttext.DefaultButton
    android:id="@+id/btnAction"
    android:layout_width="wrap_content"
    android:layout_height="28dp"
    android:gravity="center"
    android:text="文案"
    android:textColor="#2E2E3A"
    android:textSize="12sp" />
```

如果 XML 无法直接表达响应式 token，在 XML 放稳定结构，Kotlin 中设置 token：

```kotlin
binding.btnAction.customHeight = OITokens.oiButtonSizeMd
binding.btnAction.textSize = OITokens.oiButtonFontSizeMd
binding.btnAction.setPadding(
    OITokens.oiButtonPaddingXMd.toPx().toInt(),
    0,
    OITokens.oiButtonPaddingXMd.toPx().toInt(),
    0
)
```

背景圆角建议生成 shape drawable 或运行时 `GradientDrawable`。胶囊按钮优先按高度的一半设置 radius，避免 `999px` 在 Android 上产生理解偏差。

### 6.5 反向校验表

| 字段 | Figma | Token | Android |
|---|---|---|---|
| height | 56px | `oi-button-size-md -> {size-56}` | `OITokens.oiButtonSizeMd = 28dp` |
| paddingX | 28px | `oi-button-padding-x-md -> {spacing-28}` | `OITokens.oiButtonPaddingXMd = 14dp` |
| fontSize | 24px | `oi-button-font-size-md -> {font-size-24}` | `OITokens.oiButtonFontSizeMd = 12sp` |
| bg | #FFD633 | `oi-button-color-bg-yellow` | `OITokens.oiButtonColorBgYellow` |
| radius | 999px | `oi-button-radius` | capsule radius |

## 7. 通用布局映射

| Figma layout | Android XML/ViewBinding | Kotlin 处理 |
|---|---|---|
| `mode: column` | 优先 `ConstraintLayout` 垂直约束链；极简单一维局部才用 `LinearLayout orientation="vertical"` | 设置 padding/gap/margins。 |
| `mode: row` | 优先 `ConstraintLayout` 水平约束；极简单一维局部才用 `LinearLayout orientation="horizontal"` | 设置 gravity、weight、padding。 |
| `mode: none` + overlap | `FrameLayout` / `ConstraintLayout` | 仅局部使用 overlay/offset。 |
| `sizing.horizontal: hug` | `wrap_content` | 如果是按钮/标签优先 wrap。 |
| `sizing.horizontal: fixed` | 固定 dp 或 `0dp + constraint` | 用 token 或 2x 转 dp。 |
| `sizing.horizontal: fill` | `match_parent` 或 `0dp + weight/constraint` | 依据父容器判断。 |
| `gap` | 子 View margin 或 RecyclerView item decoration | Figma gap 不要从坐标反推。 |
| `padding` | 容器 padding | 按 2x 转 dp 或 token。 |

布局生成原则：

- 页面级不要使用绝对定位；只有背景、角标、装饰层可用 `FrameLayout` overlay。
- 页面根容器、卡片、复杂横纵组合、居中对齐、等宽/等高、覆盖层和响应式位置变化优先使用 `ConstraintLayout`；不要默认用 `LinearLayout` 堆层级。
- 同类型、同结构、同语义的重复元素大于 2 个时，一律使用 `RecyclerView`；不要用 `mutableListOf<ViewBinding>()` 手动 addView，也不要用 `LinearLayout` / `GridLayout` 堆静态子 View。
- `RecyclerView` 的 `Adapter` / `ViewHolder` 必须单独建 Kotlin 文件；Activity/Fragment 只负责设置 `LayoutManager`、绑定 adapter，并在 `onScreenSizeChanged(screenMode)` 中把列数、展示数量、间距等 UI 参数传给 adapter。
- XML/ViewBinding 页面点击事件默认使用 `interceptClick` 防快速重复点击；不要直接生成 `setOnClickListener`。只有连续点击、长按、拖拽/滑动联动或三方 API 强制原生 listener 时，才允许例外并在代码旁说明原因。
- Auto Layout 的 padding/gap 直接取 MCP 字段，禁止从子节点坐标猜。

## 8. 文本映射

| Figma 字段 | Android |
|---|---|
| `characters` | demo 可写 XML text；业务页面应来自 state / string resource。 |
| `fontFamily` | 优先 DefaultText 字体体系；必要时 `AppTextTypeHelper`。 |
| `fontWeight=400` | Regular。 |
| `fontWeight=500` | Medium。 |
| `fontWeight=800` | Bold。 |
| `fontWeight=1000` | Black。 |
| `fontSize` | 优先 `OITokens.fontSize*` 或组件字号 token；否则 2x 转 sp。 |
| `lineHeight` | Android `lineSpacingExtra` / `includeFontPadding` 近似，无法确认时先停下来确认。 |
| `letterSpacing` | Android `letterSpacing` 是 em 单位，必须谨慎换算。 |

生成规则：

- 新 XML 文本控件必须使用 `com.yangcong345.defaulttext.DefaultText`；按钮文字优先使用 `DefaultButton` 或项目现有 DefaultText 体系组件，不要直接生成普通 `TextView` / `Button`。
- 目标模块 inflate `DefaultText` / `DefaultButton` 时，必须确认已声明 `implementation(libs.defalutText)`；没有则只给当前模块补该依赖。
- 不要只写 `android:textStyle="bold"`；如果周边使用 `typefaceName/typefaceStyle`，按 DefaultText 规则处理。
- 选中/未选中切换字重时，两边都要恢复字体状态。

## 9. 颜色、描边、圆角、阴影映射

| Figma | Android |
|---|---|
| 单色 fills | 优先 `OITokens` color string + `toColorInt()`。 |
| 多层 fills | Android 首阶段只实现可表达层；无法确认时先停下来确认。 |
| strokes | shape drawable stroke 或 runtime background。 |
| `strokeWeight` | 2x 转 dp；0.5dp 需确认显示效果。 |
| `borderRadius` | shape corners；胶囊按钮优先 height/2。 |
| drop shadow | 可用 `elevation` / shadow drawable；无法确认时先停下来确认。 |
| inner shadow / blur / blendMode | 通常平台限制，无法确认时先停下来确认。 |
| opacity | View alpha 或颜色 alpha。 |

## 10. 图片、图标、Lottie 映射

| Figma 命名/类型 | Android 处理 |
|---|---|
| `img-*` | 作为整体图片节点；本地切图统一导出 2 倍 PNG 到 `res/drawable-xxhdpi`，远程图用 `loadImage` / `loadRoundImage`。 |
| `img-bg-*` | 背景图片；保留 scale/crop/radius。 |
| `icon-*` / `IMAGE-SVG` | 首阶段按 2 倍 PNG 切图导出到 `res/drawable-xxhdpi`；如需 VectorDrawable，必须单独确认转换流程。 |
| 系统状态栏占位 | 时间、电量、Wi-Fi、信号等只作为设计参考，不生成 Android View / Composable；真实系统状态由系统绘制。 |
| `SLICE` | 作为导出资源处理，不拆内部节点。 |
| `lottie-*` | 需要确认 lottie 依赖、json 来源、静态 fallback。 |

系统状态栏占位不生成页面节点，但真实页面的顶部标题栏、返回按钮等可交互内容必须避让系统状态栏。Compose 页面参考 `UserInfoActivity`：背景和根节点沉浸到状态栏，标题栏前使用 `WindowInsets.statusBars.asPaddingValues().calculateTopPadding()` 作为安全高度；横屏隐藏状态栏时安全高度可为 0。不要给整页根节点统一加顶部空白 padding，也不要让标题栏内容压到真实系统时间和图标。

返回、关闭、箭头等导航图标即使看起来像字符，也必须按 Figma 图标节点导出资源并用 `ImageView` / Compose `Image` 渲染；不要用 `‹`、`×`、`>` 这类文字字符伪造图标。只有设计稿明确是文字按钮时才生成文本控件。

图片代码示例：

```kotlin
binding.cover.loadRoundImage(imageUrl, radiusDp = 8f)
```

资源缺失时不要用空白 View 假装完成，必须在 audit 写：

```text
nodeId: xxx
resource: icon-arrow-right
status: 缺少资源
action: 需要导出 drawable 或确认项目图标映射
```

## 11. 页面代码生成模板

### 11.0 可执行 Codegen

当已有 `normalized-design-model.json`、`tokens.json`，以及可选 `asset-manifest.json` 时，可以调用本 skill 附带的通用 Codegen：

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

如存在图片/SVG/图标节点，先导出资源：

```bash
SKILL_DIR=<path-to-onion-figma-android-ui-skill>
FIGMA_TOKEN=<figma-token> node "$SKILL_DIR/tools/figma-to-android-asset-exporter/bin/export-assets.mjs" \
  --model <normalized-design-model.json> \
  --out <android-module>/src/main
```

资源导出约定：

- 切图资源统一使用 2 倍 PNG。
- 切图输出目录统一为 `<android-module>/src/main/res/drawable-xxhdpi`。
- 不直接把原始 SVG 写入 Android `res/drawable`；SVG 转 VectorDrawable 需要单独确认。
- Codegen 生成的 shape XML drawable 仍放在 `res/drawable`，它不是 Figma 切图资源。

通用 Codegen 输出：

- `android-ui-ir.json`
- `xml/res/layout/*.xml`
- `xml/res/drawable/*.xml`
- `xml/*ApplyTokens.kt`
- `xml/kotlin/*Activity.kt`（仅 `--mode page`）
- `compose/*.kt`
该阶段会在进程内完成 Token 匹配，并从同一份 Android UI IR 同时生成 XML/ViewBinding 和 Compose，不直接写入 Android App。尺寸类未命中 Token 时可以用 `Figma value / 2` literal fallback 落代码；非尺寸类不能静默硬编码，无法安全处理时先停下来确认。

XML/drawable 中的字面值只作为结构和预览兜底；凡是命中 Token 的 Figma 字段，运行时必须在 `onScreenSizeChanged(screenMode)` 触发的 Kotlin 刷新方法中使用 `OITokens.xxx`。响应式刷新复用 `BaseActivity` 已有机制，不为 Pad/Fold 额外生成一套规则。

Android UI IR 会保留高还原布局所需的基础信息：`bounds`、`position`、`zIndex`、`constraints`、`sizingPolicy`、父级 `gap` 转换出的子节点 `margin`。这些字段用于后续处理 AutoLayout、overlay、hug/fill/fixed 和绝对定位降级。

Activity：

```kotlin
class FigmaPageActivity : BaseActivity() {

    private val binding by lazy { ActivityFigmaPageBinding.inflate(layoutInflater) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(binding.root)
        initView()
        observeScreenSize()
    }

    private fun initView() {
        binding.back.interceptClick { finish() }
    }

    override fun onScreenSizeChanged(screenMode: ScreenMode) {
        super.onScreenSizeChanged(screenMode)
        applyTokens()
    }

    private fun applyTokens() {
        // 在这里应用 OITokens 映射。
        // 示例：
        // binding.title.textSize = OITokens.fontSize44
        // binding.card.background = GradientDrawable().apply {
        //     setColor(OITokens.colorYellow50.toColorInt())
        // }
    }
}
```

XML：

```xml
<androidx.constraintlayout.widget.ConstraintLayout
    xmlns:android="http://schemas.android.com/apk/res/android"
    android:id="@+id/rootLayout"
    android:layout_width="match_parent"
    android:layout_height="match_parent">

    <!-- 这里只保留静态层级；响应式 Token 值在 Kotlin 中设置。 -->

</androidx.constraintlayout.widget.ConstraintLayout>
```

ViewModel：

- 只有涉及 loading、error、list、input、业务数据时才生成。
- UI 层只触发事件，不在 Activity 里写请求。

## 12. 组件扩展映射

第一阶段必须支持：

| Figma 组件 | Android 映射 |
|---|---|
| `圆形按钮` | `DefaultButton` 或项目现有 DefaultText 体系按钮 + `OITokens.oiButton*` |
| Tag / 标签 | `DefaultText` + `OITokens.oiTag*` |
| Option / 选项 | 自定义组合 View 或 CheckBox + `OITokens.oiOption*` |
| Dropdown / 下拉 | Popup/自定义面板 + `OITokens.oiDropdown*` |
| ErrorBlock / 错误块 | 图片 + 标题 + 副标题 + 操作区 |
| Sheet / 底部弹层 | `BaseFullScreenDialog` + `OITokens.oiSheet*` |

未知组件处理：

1. 保留组件集名称和 variant。
2. 提取所有字段。
3. 尝试按值命中 Token。
4. 如果无法判断语义，停止问用户，不要创造组件规则。

## 13. Android 输出目标

当前默认：XML + ViewBinding。

| Figma | Android |
|---|---|
| 页面 Frame | `BaseActivity` / `BaseFragment` + XML layout |
| Vertical Auto Layout | 优先 `ConstraintLayout` 垂直约束链，极简单一维局部才用 `LinearLayout` |
| Horizontal Auto Layout | 优先 `ConstraintLayout` 水平约束，极简单一维局部才用 `LinearLayout` |
| 列表 / 重复元素大于 2 个 | `RecyclerView` + 单独 Adapter 文件 |
| 文本 | 必须使用 `DefaultText` |
| 按钮 | `DefaultButton` 或项目现有按钮；没有时先确认字体策略 |
| 图片 | `ImageView.loadImage` / `loadRoundImage` |
| 弹层 | `BaseFullScreenDialog` |

页面需要响应屏幕时：

```kotlin
observeScreenSize()

override fun onScreenSizeChanged(screenMode: ScreenMode) {
    super.onScreenSizeChanged(screenMode)
    // 刷新由 Token 和 ScreenMode 驱动的 UI
}
```

所有 Token 和屏幕适配刷新都收口到 `onScreenSizeChanged(screenMode)`。如果布局需要区分 `SM/FOLD/PAD_SM/PAD_MD/PAD_LG`，直接使用该方法入参，不要生成 `onTokensUpdated()`，也不要只依赖二分的 `isPad`。

## 14. 资源规则

| Figma 资源 | 处理 |
|---|---|
| `img-*` / 内容图片 | 作为整体资源，远程图用 ImageLoader，本地图按 2 倍 PNG 导出到 `drawable-xxhdpi`。 |
| `icon-*` / SVG | 首阶段按 2 倍 PNG 切图导出到 `drawable-xxhdpi`；VectorDrawable 需单独确认。 |
| `lottie-*` | 未确认依赖和资源来源时只保留占位。 |
| 图片填充 | 不退化成纯色，按资源和裁剪策略处理；无法确认时先停下来确认。 |

## 15. 字段核对模板

每次 Figma 生成 Android 前，先完成关键字段核对：

```markdown
# figma-android-check

## 1. 输入
| 项 | 值 |
|---|---|
| Figma URL | |
| fileKey | |
| nodeId | |
| MCP tool | |
| Frame size | |
| density policy | 2x / confirmed |

## 2. 元素清单
| nodeId | name | type | role | parent | special |
|---|---|---|---|---|---|

## 3. 字段提取
| nodeId | layout | text | fills | strokes | radius | effects | opacity |
|---|---|---|---|---|---|---|---|

## 4. Token 命中
| nodeId | field | Figma value | token | Android |
|---|---|---|---|---|

## 5. 资源与交互
| nodeId | resource/event | Android strategy | risk |
|---|---|---|---|

```

## 16. 字段核对

| nodeId | 属性 | Figma 值 | Token / Android 值 | 实现位置 | 状态 |
|---|---|---|---|---|---|
| `TODO` | height | 56px | `OITokens.oiButtonSizeMd` = 28dp | `Activity.onScreenSizeChanged` | match |

## 17. 验证级别

| 级别 | 含义 | 可声明内容 |
|---|---|---|
| L0 | 只生成代码 | 已生成，未验证。 |
| L1 | 字段核对 | 已按 Figma 字段和 Token 做代码级核对。 |
| L2 | 语法/诊断 | IDE diagnostics 或预览无明显错误。 |
| L3 | 截图对比 | 已用 Android 渲染截图和 Figma 截图对比。 |

移动端默认只主动做 L1 + IDE diagnostics。不要主动执行完整 Gradle build、assemble、compile 或下载依赖，除非用户确认。

## 18. 常见错误

- 只按 Figma 数值硬编码，不查 `OITokens`。
- 把 MCP 返回的 React/Tailwind/CSS 当 Android 实现依据。
- 只看截图，不读取节点字段。
- 把组件实例拆成一堆绝对定位 View。
- 新文本控件直接用 `TextView`，漏掉 `DefaultText` 字体体系。
- 新点击事件直接用 `setOnClickListener`，漏掉 `interceptClick` 防重复点击。
- 声称 1:1 还原，但没有字段核对或截图验证。
