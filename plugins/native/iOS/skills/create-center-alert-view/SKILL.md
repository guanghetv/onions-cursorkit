---
name: create-center-alert-view
description: 创建中间弹框（Center Alert）UIView，复用遮罩、居中白底卡片、顶部标题栏、关闭按钮、show/dismiss 动画、输入校验和复制交互。用于新增中间弹框或抽取 YCLearnPaperEmailView、YCLearnPaperNetDiskView 这类弹框共性时。触发词：中间弹框、居中弹窗、alert view、邮箱弹框、网盘弹框、复制弹框。
---

# 创建中间弹框

**代码唯一真相是样板间**（输入型）或工程对标页（展示复制型）；禁止重写蒙层/顶栏/居中。

## 前置检查

1. **输出差异清单**（见 `ycmath-ios-dev-assistant` SKILL）
2. **定类型**：
   - **输入提交** → 复制 `samples/center-alert-form/`
   - **展示复制** → 对照 `YCLearnPaperNetDiskView`（同样只覆盖基类钩子，不另起组织）
3. 规矩：`references/rules/common.md` + `swift.md`

## 技术底座

| 层 | 位置 |
|----|------|
| 基类 | `YCPlatformUIKits` → `YCCommonCenterAlertBaseView` |
| 样板（输入） | `samples/center-alert-form/YCFeatureDemoCenterAlertView.swift` |
| 工程对标 | `YCLearnPaperEmailView`、`YCLearnPaperNetDiskView` |

## 子类只覆盖这些钩子

| 钩子 | 用途 |
|------|------|
| `alertTitle()` | 顶栏标题 |
| `alertContentSize()` | 卡片宽高 |
| `alertTitleFont()` | 可选 |
| `buildAlertBody(in:)` | 业务内容（唯一拼装入口） |

展示用 `show()` / `dismiss()`；横屏输入可用 `keyBoardMovementAnimation`。

## 创建步骤（缝合）

1. 复制样板（或 NetDisk 对标）到 `VC/<模块>/View/`，改类名
2. 改标题、尺寸、`buildAlertBody` 内控件与校验/回调
3. 不要改基类；不要在 hook 外再 `createBaseUI`
4. 交付：相对样板/对标改了什么 + 手测（含键盘横屏若相关）

### 禁止

- 自行实现全屏蒙层、紫色顶栏、居中布局
- 用本 skill 旧内联 Base 模板替代 Pod 基类
- 把布局逻辑塞进与 `buildAlertBody` 无关的多处 `setupXxx`

## 横竖屏 / 断点（样板已示范，勿删）

- `alertContentSize` / 间距 / 字号用 `BPoint` 五档
- 内容随断点变尺寸时：`keepContentWhenOrientationChanged = false`（否则基类只居中不重建）
- 子类补 `addBreakPointChangeObserve`；方向监听基类已有
- 手测：手机竖横 + 键盘、`fold`、Pad 分档

## 检查清单

- [ ] 已输出差异清单并复制样板/对标
- [ ] 继承 `YCCommonCenterAlertBaseView`
- [ ] 内容只在 `buildAlertBody`；保留 `BPoint` 与重建策略
- [ ] 启用/禁用按钮视觉与邻近弹框一致；闭包 `[weak self]`
