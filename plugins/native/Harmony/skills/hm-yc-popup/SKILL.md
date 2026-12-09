---
name: hm-yc-popup
description: >-
  HarmonyOS 项目 @yangcong/popup 弹窗 SDK 使用指南。涉及自定义弹层、底部/居中弹窗、Loading 弹窗、依附/气泡弹窗、弹窗关闭栈时，必须先查本 skill，禁止自建等价 CustomDialog 管理器。Use when implementing popups, overlays, bottom sheets, or custom dialog builders in HarmonyOS/ArkTS code.
---

# YC Popup 弹窗库

> 包名：`@yangcong/popup`  
> 导入：`import { YCPopup, PopupCallback, PopupAction, PopupPosition } from '@yangcong/popup'`

## 强制规则

1. **统一入口**：`YCPopup.Builder()` 链式配置后 `.show()`；关闭用 `YCPopup.dismiss()` / `dismissTop()` / `dismissAll()`。
2. **无需初始化**：零侵入，不必在根布局注册；可在 Helper / ViewModel 等非 UI 层调用（对齐 `VerifyImageDialogHelper`）。
3. **禁止深路径**：只从 `@yangcong/popup` 导入；勿写 `@yangcong/popup/src/main/ets/...`（`Builder` 未从 Index 导出，用 ArkUI `wrapBuilder` 即可）。
4. **项目主路径 `asCustom`**：自定义内容用 `asCustom(wrapBuilder(@Builder), params)`，并设 `setWrap(false)`（业务自管圆角/内边距）。
5. **与 hm-yc-uikit 分工**：标准 Alert/Sheet（导航栏、确认取消文案）用 `YCUIAlert`；全自定义 `@Builder` 底部/居中浮层用本库。

## 场景速查

| 需求 | 选用 |
|------|------|
| 自定义底部/居中弹层（项目 99%） | `YCPopup.Builder().setWrap(false).asCustom(wrapBuilder(...), data).show()` |
| 关闭当前弹窗 | `YCPopup.dismiss()` 或 `dismissTop()`（二者等价） |
| 关闭全部弹窗 | `YCPopup.dismissAll()` |
| 内置 Loading 弹窗 | `Builder().asLoading('文案').show()` |
| 内置确认/输入/列表 | `asConfirm` / `asInputConfirm` / `asBottomList` / `asCenterList` |
| 依附某组件 ID | `atView('id').asAttach(...)` 或 `asBubble` |
| 侧滑/局部遮罩/定点 | `asDrawer` / `atView+asPartShadow` / `setOffset+asPosition` |
| 继承扩展弹窗类 | `asCustomPopup(new XxxPopup())`，基类见 Index 的 `Base*Popup` |
| 全局默认样式 | `YCPopup.setMaskColor` / `setBorderRadius` 等（启动可选） |

## 项目惯例（asCustom）

```typescript
import { YCPopup } from '@yangcong/popup'

@Builder
function myDialogBuilder(model: MyModel) {
  MyDialogView({ model: model, onClose: () => { YCPopup.dismissTop() } })
}

// 展示（对齐 MinePage / QrCodePage / UserQuestionnaireHelper）
YCPopup.Builder()
  .setWrap(false)
  .setAutoDismiss(true)              // 操作后是否自动关，强交互弹窗可 false
  .setDismissOnBackPressed(true)     // 护眼等不可关场景设 false
  .setDismissOnTouchOutside(false)   // 验证码、问卷等常 false
  .setMaskColor('#66000000')
  .setAlignment(DialogAlignment.Bottom) // 或 Center（EyeProtectionTool）
  .setBackgroundColor('#11000000')   // 可选，半透明底
  .asCustom(wrapBuilder(myDialogBuilder), model)
  .show()
```

**Helper 封装**（搜 `VerifyImageDialogHelper`）：`showDialog` 内 `Builder...show()`，`dismiss()` 内 `YCPopup.dismissTop()`。

## 关闭栈

| 方法 | 说明 |
|------|------|
| `YCPopup.dismiss()` | 关闭最顶层（实现同 `dismissTop`） |
| `YCPopup.dismissTop()` | 关闭最顶层 |
| `YCPopup.dismissAll()` | 关闭全部（年级选择、护眼确认等） |

## 内置弹窗（库支持、项目少用）

```typescript
// Loading（与 YCUILoading 二选一；本项目 HUD 多用 hm-yc-uikit）
YCPopup.Builder().setDismissOnTouchOutside(false).asLoading('加载中...').show()

// 确认框（简单文案；复杂 UI 仍用 asCustom 或 YCUIAlert）
YCPopup.Builder()
  .setPopupCallback({
    onAction: (action?: PopupAction) => { action?.dismiss() },
  })
  .asConfirm('标题', '内容')
  .show()
```

## Index 导出

| 导出 | 说明 |
|------|------|
| `YCPopup` | `Builder()`、`dismiss*`、全局 `setXxx` |
| `PopupCallback` / `PopupAction` | 内置弹窗回调 |
| `PopupPosition` | 依附/气泡方位 |
| `LoadingPopup` | Loading 实现类（一般通过 `asLoading`） |
| `BasePopup` / `BaseCenterPopup` / `BaseBottomPopup` 等 | `asCustomPopup` 继承用 |

## Builder 常用配置（链式）

| 方法 | 说明 |
|------|------|
| `setWrap(false)` | 自定义内容自管样式（项目默认） |
| `setAlignment` | `DialogAlignment.Bottom` / `Center` 等 |
| `setMaskColor` / `setBackgroundColor` | 遮罩与内容区背景 |
| `setAutoDismiss` | 点击确认等是否自动关闭 |
| `setDismissOnTouchOutside` / `setDismissOnBackPressed` | 蒙层、返回键 |
| `setPopupCallback` | `beforeShow` / `onDismiss` / `onAction` |
| `atView(id)` | 依附组件，配合 `asAttach` / `asPartShadow` / `asBubble` |
| `asCustom` / `asCustomPopup` | 自定义 UI |

## 与相关 skill 协作

| 场景 | 选用 |
|------|------|
| 标准 Alert/Sheet（导航栏+按钮） | `YCUIAlert`（hm-yc-uikit） |
| 全屏 Loading HUD | `YCUILoading`（hm-yc-uikit） |
| 轻 Toast | `YCToastManager`（hm-yc-utils） |
| 弹窗内路由返回 | `YCRouter.pop()`（hm-yc-router） |
| 截图分享弹层 | `YCSnapshotUtil` + `asCustom`（搜 `QrCodePage`） |
