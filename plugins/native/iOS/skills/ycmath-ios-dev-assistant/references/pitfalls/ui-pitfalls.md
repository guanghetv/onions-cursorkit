# UI 踩坑文档

> SwitchUI / 布局 / 横竖屏 / 弹框等。入库流程见 [README.md](README.md)。  
> 下一可用 ID：按文中最大 `PIT-UI-N` + 1。

---

## PIT-UI-001｜SwitchUI 百分比尺寸只支持一次减法

| 字段 | 内容 |
|------|------|
| 标签 | SwitchUI, height, width, 百分比, contentHost |
| 发现日期 | 2026-07-28 |
| 更新日期 | 2026-07-28 |
| 来源模块 | YCAddressEdit |
| 价值 | 可复用 / 易再犯 / 文档未写清 |
| SKILL 升格 | 已写入「硬性约定 §9」与「UI 注意点 · 一次减法」 |

### 错误表现

主内容区 `contentHost` 高度算错：与底部固定栏重叠，或留白异常；横竖屏刷新后仍不对。

### 错误写法

```swift
// 链式多段减法 —— SwitchUI 不支持
.contentHost.height("100%-\(navH)-\(bottomH)")
```

### 正确写法

```swift
// 先加总固定区，再一次减法；建议 Float(...)
.height("100%-\(Float(navH + bottomH))")
```

### 根因

百分比字符串只解析 `"100%-N"` 一段「百分比 − 一个数」；多段 `-` 会解析失败或只减第一段。工程对标：`YCAccountSettingVC`、`YCMyQRCodeVC`。

### 补充

`build()` 与 `reloadUI()` 须同一套公式。手测：竖屏 / 横屏 / fold 下内容底与保存栏不重叠。

---

## PIT-UI-002｜SwitchUI 子视图居中勿对 UIImageView/UILabel 调 alignSelf

| 字段 | 内容 |
|------|------|
| 标签 | SwitchUI, alignSelf, SColumn, SRow, 居中 |
| 发现日期 | 2026-07-28 |
| 更新日期 | 2026-07-28 |
| 来源模块 | YCBindWeChat |
| 价值 | 可复用 / 易再犯 |
| SKILL 升格 | 无 |

### 错误表现

编译报错：`value of type 'UIImageView' has no member 'alignSelf'`（`UILabel` / 普通 `UIView` 同理）。

### 错误写法

```swift
UIImageView(image: img)
    .width(66).height(66)
    .alignSelf(.center) // UIKit 控件无此 API
```

### 正确写法

```swift
// 用 SRow 包一层；横向居中用 alignContent（见 PIT-UI-003），勿用 alignSelf
SRow([
    UIImageView(image: img).width(66).height(66),
])
.width("100%")
.height(66)
.alignContent(.center)
```

### 根因

`alignSelf` 属于 SwitchUI 容器布局属性，不是 `UIView`/`UIImageView`/`UILabel` 的链式扩展；子控件横向居中用 `SRow` + `.alignContent(.center)`。

### 补充

绑定微信页 OC→Swift 仿写时踩到；与百分比一次减法无关。勿把 `justifyContent` 当成横向居中（`SRow` 上 `justifyContent` 管纵向）。

---

## PIT-UI-003｜SRow 默认居左，居中 UI 必须写 alignContent(.center)

| 字段 | 内容 |
|------|------|
| 标签 | SwitchUI, SRow, alignContent, 居中, 默认居左 |
| 发现日期 | 2026-07-28 |
| 更新日期 | 2026-07-28 |
| 来源模块 | 通用（设计稿居中页） |
| 价值 | 可复用 / 易再犯 / 默认值易漏 |
| SKILL 升格 | 已写入「UI 注意点 · SRow 居中」 |

### 错误表现

设计稿横向居中的图标、标题、按钮组等，实机却贴左；或以为「父容器宽 100% 会自动居中」而漏写对齐。

### 错误写法

```swift
// SRow 默认 alignContent = left，不写则整排居左
SRow([
    iconView,
    titleLabel,
])
.width("100%")
.height(80)
// 缺少 .alignContent(.center)
```

### 正确写法

```swift
SRow([
    iconView,
    titleLabel,
])
.width("100%")
.height(80)
.alignContent(.center) // UI 要居中时必须显式写，不能省略
```

### 根因

`SRow` 主轴（横向）默认 `alignContent(.left)`。需要整排或子项视觉居中时，**必须** `.alignContent(.center)`，不能靠「看起来会居中」省略。

| API（在 SRow 上） | 管哪一轴 | 居中取值 |
|-------------------|----------|----------|
| `alignContent` | 横向（主轴） | `.center` / `.left` / `.right` / `.equallyWidth` |
| `justifyContent` | 纵向（交叉轴） | `.center` / `.top` / `.bottom` |

### 补充

- 设计稿明确居中的 `SRow`：差异清单 / 自检时核对是否写了 `.alignContent(.center)`。
- `SColumn` 已 `.alignContent(.center)` 时，一级子布局一般不要再设 `left`，除非故意偏左（见 SwitchUI 文档注意点）。
- 与 PIT-UI-002 配套：不要对 `UIImageView`/`UILabel` 调 `alignSelf`，改用本条的 `SRow` + `alignContent`。

## PIT-UI-004｜OC 不能直接调用 Swift 屏幕宏

| 字段 | 内容 |
|------|------|
| 标签 | OC, 屏幕, 安全区, YCPlatformScreen |
| 发现日期 | 2026-10-22 |
| 更新日期 | 2026-10-22 |
| 来源模块 | YCBackDoorHomeButton |
| 价值 | 可复用 / 易再犯 |
| SKILL 升格 | 无 |

### 错误表现

OC 文件编译报 `use of undeclared identifier 'ycScreenWidth'`，以及 `topSafeAreaHeight` / `leftSafeAreaHeight` 隐式声明。

### 错误写法

```objc
CGFloat screenWidth = ycScreenWidth;
UIEdgeInsets insets = UIEdgeInsetsMake(topSafeAreaHeight(), leftSafeAreaHeight(), bottomSafeAreaHeight(), rightSafeAreaHeight());
```

### 正确写法

```objc
CGSize screenSize = self.window ? self.window.bounds.size : [UIScreen mainScreen].bounds.size;
UIEdgeInsets insets = UIEdgeInsetsZero;
if (@available(iOS 11.0, *)) {
    insets = self.window.safeAreaInsets;
}
```

### 根因

`ycScreenWidth`、`topSafeAreaHeight()`、`leftSafeAreaHeight()` 是 Swift 计算属性/函数，没有暴露给 OC。OC 里继续用已桥接的 `PortraitScreenWidth`，或直接读 `UIScreen` / `window.safeAreaInsets`。横竖屏要跟着变时，用窗口实时尺寸和安全区，不要用启动时写死的 `TopSafeAreaHeight`。

### 补充

`PortraitScreenWidth` / `PortraitScreenHeight` 能在 OC 里用，但不会随横竖屏改变。
