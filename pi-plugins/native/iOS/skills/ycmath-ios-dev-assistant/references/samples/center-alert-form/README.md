# 中间弹框样板间（输入提交型）

> 复制本文件到工程，只改胶水点。蒙层 / 顶栏 / 居中 / `show`/`dismiss` / **方向监听** 由 **`YCCommonCenterAlertBaseView`** 提供。

## 文件

- `YCFeatureDemoCenterAlertView.swift` → 落地为 `YCXxxAlertView.swift`

## 横竖屏 & 断点（样板已接）

| 能力 | 做法 |
|------|------|
| 方向 | 基类 `addOrientationChangeObserve` → `updateView(isLandscape:)` |
| 断点 | 子类补 `addBreakPointChangeObserve`，Pad 分档变化也重建 |
| 重建策略 | `keepContentWhenOrientationChanged = false`（尺寸走 `BPoint`，不能只平移居中） |
| 卡片尺寸 / 字号 / 间距 | `alertContentSize` + `buildAlertBody` 内 `BPoint` |
| 键盘 | 横屏或 `fold` 时 `keyBoardMovementAnimation` |

## 只改这些

| 位置 | 改什么 |
|------|--------|
| 类名 | `YCFeatureDemoCenterAlertView` → 真实名 |
| `alertTitle` / `alertContentSize` 的 BPoint | 标题与卡片尺寸 |
| `buildAlertBody` | placeholder、按钮文案、校验与回调 |

## 不要改

- 继承 `YCCommonCenterAlertBaseView`
- 改回「只 `iPad ?`、不听断点」
- 在内容依赖尺寸时把 `keepContentWhenOrientationChanged` 设回 `true`（会只居中不重建）

## 展示复制型？

对照 `YCLearnPaperNetDiskView`，同样用 `BPoint` + `keepContentWhenOrientationChanged = false`。

## 调用示例

```swift
let alert = YCFeatureDemoCenterAlertView(
    isLandscape: YCUIBreakPointTools.shared.currOrientation == .landscape,
    submitCallback: { _ in },
    closeCallback: { }
)
alert.show()
```

## 手测

- [ ] 手机竖 / 横（含键盘抬升）
- [ ] iPad 竖 / 横，卡片宽高随断点变化
- [ ] 旋转过程中输入框与按钮不错位
- [ ] 关闭与提交回调

## 对照

- `YCLearnPaperEmailView` / `YCLearnPaperNetDiskView`
- 基类：`YCPlatformUIKits` → `YCCommonCenterAlertBaseView`
