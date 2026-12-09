# 底部选项弹框样板间

> 复制本文件到工程，只改胶水点。蒙层 / 滑入动画 / 头部 / 横屏安全区由 **`YCBottomAlertBaseView`** 提供。

## 文件

- `YCFeatureDemoBottomAlertView.swift` → 落地为 `YCXxxAlertView.swift`

## 横竖屏 & 断点（样板已接）

| 能力 | 做法 |
|------|------|
| 五档断点 | `YCBreakPointType` + `BPoint(type:fold:sm:pad_sm:pad_md:pad_lg:)` 管行高/字号/内边距/列表高度 |
| 方向变化 | 监听 `addOrientationChangeObserve` → `updateView(isPortrait:)` → `rebuildForOrientation` |
| 断点变化 | 监听 `addBreakPointChangeObserve` → 同上 |
| 安全区 | 横屏左右 inset 由基类 `setupContentContainer`；底部加 `bottomSafeAreaHeight()` |
| 宿主级联 | 父 VC / 筛选项也可在自己的 `updateView` 里再调一次（对标 MyCaches） |

断点含义：`fold` 手机横屏 · `sm` 手机竖屏 · `pad_sm/md` Pad 竖 · `pad_lg` Pad 横。

## 只改这些

| 位置 | 改什么 |
|------|--------|
| 类名 | `YCFeatureDemoBottomAlertView` → 真实名 |
| `alertTitleText()` | 标题 |
| `titles` / 默认选中 / `selectItemClick` | 业务 |
| `BPoint(...)` 数值 | 仅设计稿明确要求时改 |

## 不要改

- 继承 `YCBottomAlertBaseView`
- 去掉方向/断点监听后只写死 `iPad ?`
- 自行再写遮罩 + 底部动画

## 调用示例

```swift
let alert = YCFeatureDemoBottomAlertView(
    frame: .zero,
    titles: ["选项A", "选项B"],
    selectIndex: 0,
    isPortrait: YCUIBreakPointTools.shared.currOrientation == .portrait
)
alert.selectItemClick = { _, _ in }
alert.show(view: hostView)

// 宿主若已有统一 updateView（可选级联）：
// alert.updateView(isPortrait: isPortrait)
```

## 手测

- [ ] 手机竖屏 / 横屏（fold）弹出与旋转
- [ ] iPad 竖（pad_sm/md）与横（pad_lg）
- [ ] 点蒙层、关闭、选项回调
- [ ] 横屏左右安全区无裁切

## 对照

- `YCMyCachesSelectStateAlertView` / `YCMyCachesSelectPublisherAlertView`
- 基类：`YCPlatformUIKits` → `YCBottomAlertBaseView`
