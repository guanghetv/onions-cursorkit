---
name: hm-yc-uikit
description: >-
  HarmonyOS 项目 @yangcong/uikit UI 组件库使用指南。涉及 Loading、Alert 弹窗、导航栏、按钮、空态、富文本、Lottie、选图、DesignTokens、防抖节流时，必须先查本 skill 选用已有组件，禁止重复实现等价 UI。Use when implementing dialogs, navigation bars, buttons, loading HUD, or UI components in HarmonyOS/ArkTS code.
---

# YC UIKit 组件库

> 包名：`@yangcong/uikit`  
> 导入：`import { YCUILoading, YCUIAlert, YCUIButton, ... } from '@yangcong/uikit'`

## 强制规则

1. **优先用库组件**：Loading / Alert / 导航栏 / 按钮等，禁止自建等价 CustomDialog 或通用 HUD。
2. **统一从 Index 导入**：`@yangcong/uikit`（含 `LottieController`）；勿写 `@yangcong/uikit/src/main/ets/...` 深路径。
3. **Loading 需 bindStruct**：Entry/Launch 页 `YCUILoading.bindStruct(this)`（搜 `LaunchPage`），否则 HUD 可能无法正常展示。
4. **Alert 需传 this**：`YCUIAlert.show(this)` 用于 `bind(this)`，自定义内容用 `setBlankContentArea`。
5. **导航栏选型**：新页面优先 `YCUINavigationBarV2` + `YCUINavigationBarConfigV2`；旧页仍用 `YCUINavigationBar`。

## 组件速查

| 需求 | 选用 |
|------|------|
| 加载中 / 成功 / 失败 HUD | `YCUILoading` |
| 弹窗 / 底部 Sheet | `YCUIAlert` + `YCUIAlertConfig` |
| 页面顶部导航 | `YCUINavigationBar` 或 `YCUINavigationBarV2` |
| 标准按钮 | `YCUIButton` + `YCUIButtonConfig` |
| 空列表占位 | `YCUINoDataView` |
| 协议富文本 | `YCRichTextLayout` + `TextInfo` |
| Lottie 动画 | `YCUIKitLottie` + `LottieController` |
| 图片转 Base64 | `YCChooseImageUtils.imageFileToBase64(path)` |
| 设计 Token 色值/圆角 | `import { color_gray_50, border_radius_16, ... } from '@yangcong/uikit'` |
| 点击防抖 / 节流 | `debounce` / `throttle` |

## YCUILoading

```typescript
YCUILoading.showLoading()           // 或 showLoading('加载中...')
YCUILoading.showSuccess('操作成功')
YCUILoading.showFailure('操作失败')
YCUILoading.hide()

// Launch 页一次
YCUILoading.bindStruct(this)
```

网络/异步流程：`showLoading` → 完成/失败 → `hide`（成对调用，避免泄漏）。

## YCUIAlert（项目惯例）

```typescript
import { YCUIAlert, YCUIAlertConfig, YCUIAlertStyle, YCUIAlertNavigationBarType } from '@yangcong/uikit'

let config = new YCUIAlertConfig()
config.style = YCUIAlertStyle.SHEET  // 或 YCUIAlertStyle.ALERT
config.navigationBarType = YCUIAlertNavigationBarType.NORMAL
config.defaultStyle.textContent = '提示文案'
config.defaultStyle.confirmClicked = () => { YCUIAlert.dismiss() }
config.defaultStyle.cancelClicked = () => { YCUIAlert.dismiss() }

YCUIAlert.setConfig(config, () => { /* 关闭回调 */ })
YCUIAlert.setBlankContentArea(this.customContent.bind(this))  // 自定义区域，可选
YCUIAlert.show(this)

YCUIAlert.dismiss()
```

纯文案弹窗只配 `defaultStyle` 即可；自定义区域用 `setBlankContentArea`。Sheet 标题等见 `config.defaultStyle.sheetTitle`。对齐同模块已有弹窗。

## YCUINavigationBar

```typescript
// V1（旧页）
@State navigationConfig = new YCUINavigationBarConfig()
navigationConfig.title = '标题'
navigationConfig.backType = YCUINavigationBarBackType.LIGHT_BACK

YCUINavigationBar({
  config: $navigationConfig,
  onBackClicked: () => { YCRouter.pop() },
})

// V2（新页优先）
@State navigationConfig = new YCUINavigationBarConfigV2()
YCUINavigationBarV2({ config: $navigationConfig, onBackClicked: () => { ... } })
```

## YCUIButton

```typescript
@State buttonConfig = new YCUIButtonConfig()
buttonConfig.title = '确定'
buttonConfig.colorType = YCUIButtonColorType.YELLOW
buttonConfig.backgroundType = YCUIButtonBackgroundType.SHADING
buttonConfig.cornerType = YCUIButtonCornerType.RADIUS_HALF_BORDER_REGULAR

YCUIButton({
  config: $buttonConfig,
  onTapClicked: () => { /* ... */ },
})
```

枚举：`YCUIButtonConfigSizeType`、`YCUIButtonColorType`、`YCUIButtonBackgroundType`、`YCUIButtonCornerType`、`YCUIButtonArrowType`。辅助方法：`setFontSize`、`setBorderStyle`、`setColor`。

## 其他组件

```typescript
// 空态
YCUINoDataView({ tips: '暂无数据' })

// 富文本（协议等）
@State layout = new YCRichTextLayout.Layout()
YCRichTextLayout({ model: this.layout })

// Lottie（用 animationPath / animationUri，无 path 参数）
YCUIKitLottie({
  controller: this.lottieController,
  animationPath: 'lottie/xxx.json',
  autoPlay: true,
})

// 本地图转 Base64（Bridge/作业上传等）
let base64 = YCChooseImageUtils.imageFileToBase64(filePath)

// 防抖（默认 delay 1000ms，可按需传第二参数）
.onClick(debounce((event) => { /* ... */ }, 300))
```

## Index 导出一览

| 导出 | 说明 |
|------|------|
| `YCUILoading` | Loading HUD 单例方法集 |
| `YCUIAlert` | 弹窗 `setConfig` / `show` / `dismiss` |
| `YCUINavigationBar` / `V2` | 导航栏 |
| `YCUIButton` + Config + 枚举 | 按钮 |
| `YCUINoDataView` | 空态 |
| `YCRichTextLayout` / `TextInfo` | 富文本 |
| `YCUIKitLottie` / `LottieController` | Lottie |
| `YCChooseImageComponent/Page/Utils` | 选图（项目常用 `imageFileToBase64`） |
| `debounce` / `throttle` | 点击节流 |
| `color_*` / `border_radius_*` 等 | Design Token 常量（`export *`，按名导入） |

## 与相关 skill 协作

| 场景 | 选用 |
|------|------|
| 页面返回 | `YCRouter.pop()`（hm-yc-router） |
| 自定义底部/居中浮层（`@Builder`） | `YCPopup`（hm-yc-popup），非 `YCUIAlert` |
| Toast 轻提示 | `YCToastManager`（hm-yc-utils），与 Loading 区分 |
| 屏幕尺寸 | `YCScreenUtils`（hm-yc-utils） |
