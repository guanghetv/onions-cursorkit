---
name: create-bottom-alert-view
description: 创建可复用的底部弹框（Bottom Alert / Action Sheet）UIView，支持遮罩点击关闭、底部滑入滑出动画、横竖屏与 iPad 安全区适配、选项回调与确认按钮。用于新增底部弹框或把现有弹框抽取成通用结构时。触发词：底部弹框、bottom sheet、action sheet、半屏弹窗、从底部弹出、弹框抽取。
---

# 创建底部弹框

**代码唯一真相是样板间**；蒙层/动画/头部已在平台基类，禁止再造一套。

## 前置检查

1. **输出差异清单**（见 `ycmath-ios-dev-assistant` SKILL）
2. **复制样板间**：`ycmath-ios-dev-assistant/references/samples/bottom-alert-select/`
3. 规矩：`references/rules/common.md` + `swift.md`（按需）
4. 确认交互：点选即关 / 底部确认后再关（确认型对照 `YCMyCachesSelectPublisherAlertView`）

## 技术底座（不要复制进业务仓库）

| 层 | 位置 |
|----|------|
| 基类 | `YCPlatformUIKits` → `YCBottomAlertBaseView` |
| 样板子类 | `samples/bottom-alert-select/YCFeatureDemoBottomAlertView.swift` |
| 工程对标 | `YCMyCachesSelectStateAlertView`、`YCMyCachesSelectPublisherAlertView` |

## 创建步骤（缝合）

1. 复制样板到 `VC/<模块>/View/`，改类名
2. 只改胶水点：标题、`titles`、默认选中、`selectItemClick` / `closeClick`
3. 横竖屏：调用样板同款 `updateView(isPortrait:)` → `rebuildForOrientation`
4. `show(view:)` 挂到宿主；交付说明相对样板改了什么

### 禁止

- 重写全屏遮罩 + 底部滑入动画
- 不继承 `YCBottomAlertBaseView` 另起 UIView 组织方式
- 用本 skill 旧内联 Base 模板生成（以 Pod 基类 + 样板间为准）

## 横竖屏 / 断点（样板已示范，勿删）

- 尺寸用 `BPoint(type:fold:sm:pad_sm:pad_md:pad_lg:)`，禁止只写死 `iPad ?`
- 方向 / 断点变化 → `updateView` → `rebuildForOrientation`
- 手测：手机竖横、`fold`、Pad 竖横；横屏安全区与底部 `bottomSafeAreaHeight`

## 检查清单

- [ ] 已输出差异清单并复制样板
- [ ] 继承 `YCBottomAlertBaseView`
- [ ] 保留方向 + 断点监听与 `BPoint` 布局
- [ ] 闭包 `[weak self]`；手测竖横屏 / 断点 + 点蒙层/关闭
