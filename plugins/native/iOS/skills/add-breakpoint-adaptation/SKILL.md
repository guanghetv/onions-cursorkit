---
name: add-breakpoint-adaptation
description: 为现有页面添加横竖屏断点适配支持，处理不同设备尺寸（手机横竖屏、iPad 多种尺寸）的布局变化。在用户需要适配 iPad、横竖屏、多尺寸设备时使用。触发词：横竖屏适配、iPad 适配、断点适配、屏幕适配、多设备支持。
---

# 添加断点适配

为 YCMath-iOS 项目的页面添加横竖屏断点适配支持。

## 前置检查

1. **调用 MCP 获取屏幕适配规范**：
   - 调用 `user-ycmath` 的 `get_ycmath_project_rules` 获取屏幕适配部分规范

2. **分析当前页面**：
   - 读取页面代码，识别布局方式（SwitchUI / YogaKit / Frame）
   - 确认是否已有横竖屏适配代码
   - 识别需要适配的 UI 元素

## 断点类型

项目使用5种屏幕断点：

```swift
@objc public enum YCBreakPointType: Int {
    case fold = 0  // 手机横屏
    case sm        // 手机竖屏
    case pad_sm    // pad-竖屏-小
    case pad_md    // pad-竖屏-中
    case pad_lg    // pad-横屏-大
}
```

## 适配步骤

### 1. 导入必需库

确保页面已导入：

```swift
import YCPlatformScreen
```

### 2. 添加横竖屏支持属性

在 ViewController 中添加/确认：

```swift
override func viewWillLayoutSubviews() {
    if self.isYCAutoOrientation, layoutTimes > 0 {
        reloadUI()
    }
    layoutTimes += 1
}

open override var prefersStatusBarHidden: Bool {
    return YCUIBreakPointTools.shared.currOrientation == .landscape
}
```

### 3. 实现 reloadUI 方法

**SwitchUI 页面**：

```swift
func reloadUI() {
    let statusBarHeight = statusBarHeight()
    let navBarHeight = navBarHeight()
    
    // 更新左右安全区域
    self.root?.paddingLeft(leftSafeAreaHeight()).paddingRight(rightSafeAreaHeight())
    
    // 更新导航栏位置
    self.navView?.height(statusBarHeight + 44.0).position([.left: leftSafeAreaHeight(), .top: 0.0])
    self.navbarView?.top(statusBarHeight)
    
    // 更新内容区域
    self.scrollView?.height("100%-\(navBarHeight)").top(navBarHeight)
    
    // 重新布局
    self.root?.layout(true)
}

/// 状态栏高度
func statusBarHeight() -> CGFloat {
    return self.isYCPortraitMode ? TopSafeAreaHeight : 0.0
}

/// 导航栏高度
func navBarHeight() -> CGFloat {
    return statusBarHeight() + 44.0
}
```

**YogaKit 页面**：

```swift
func reloadUI() {
    let statusBarHeight = self.isYCPortraitMode ? TopSafeAreaHeight : 0.0
    let navBarHeight = statusBarHeight + 44.0
    
    // 更新导航栏布局
    navView.configureLayout { layout in
        layout.isEnabled = true
        layout.width = YGValue(ycScreenWidth)
        layout.height = YGValue(navBarHeight)
        layout.left = YGValue(leftSafeAreaHeight())
    }
    
    // 更新内容区域布局
    contentView.configureLayout { layout in
        layout.isEnabled = true
        layout.width = YGValue(ycScreenWidth - leftSafeAreaHeight() - rightSafeAreaHeight())
        layout.height = YGValue(ycScreenHeight - navBarHeight)
        layout.top = YGValue(navBarHeight)
    }
    
    view.yoga.applyLayout(preservingOrigin: true)
}
```

### 4. 使用断点检测工具

**监听断点变化**：

```swift
override func viewDidLoad() {
    super.viewDidLoad()
    
    // 监听断点变化
    YCUIBreakPointTools.shared.addBreakPointChangeObserve(identifer: "YC页面名VC") { [weak self] type in
        guard let self = self else { return }
        self.handleBreakPointChange(type)
    }
}

func handleBreakPointChange(_ type: YCBreakPointType) {
    switch type {
    case .fold:
        // 手机横屏布局
        break
    case .sm:
        // 手机竖屏布局
        break
    case .pad_sm:
        // iPad 竖屏小尺寸
        break
    case .pad_md:
        // iPad 竖屏中尺寸
        break
    case .pad_lg:
        // iPad 横屏大尺寸
        break
    }
    reloadUI()
}

deinit {
    // 移除观察者
    YCUIBreakPointTools.shared.removeBreakPointChangeObserve(identifer: "YC页面名VC")
}
```

**使用断点数值函数**：

```swift
// 根据断点返回不同数值
let padding = BPoint(
    type: YCUIBreakPointTools.shared.currType,
    fold: 10,    // 手机横屏
    sm: 20,      // 手机竖屏
    pad_sm: 30,  // iPad 竖屏小
    pad_md: 40,  // iPad 竖屏中
    pad_lg: 50   // iPad 横屏大
)
```

### 5. 安全区域处理

使用以下全局函数获取安全区域：

```swift
TopSafeAreaHeight         // 顶部安全区域（刘海/状态栏）
BottomSafeAreaHeight      // 底部安全区域（Home Indicator）
leftSafeAreaHeight()      // 左侧安全区域（横屏时）
rightSafeAreaHeight()     // 右侧安全区域（横屏时）
```

**关键要点**：
- 横屏时状态栏高度为 0
- 横屏时左右安全区域需要考虑
- 竖屏时上下安全区域需要考虑

## 屏幕尺寸工具

```swift
// 会随横竖屏变化的尺寸
ycScreenWidth            // 当前屏幕宽度
ycScreenHeight           // 当前屏幕高度

// 固定的竖屏尺寸
PortraitScreenWidth      // 竖屏宽度
PortraitScreenHeight     // 竖屏高度

// 固定的横屏尺寸
LandscapeScreenWidth     // 横屏宽度
LandscapeScreenHeight    // 横屏高度

// 缩放比例
ScaleW                   // 宽度缩放比例（基准 375）
ScaleH                   // 高度缩放比例（基准 667）
ScalePW                  // iPad 宽度缩放比例（基准 768）
ScalePH                  // iPad 高度缩放比例（基准 1024）

// 设备判断
iPad                     // 是否为 iPad
```

## 适配检查清单

添加适配后，验证以下内容：

- [ ] 导入了 `YCPlatformScreen`
- [ ] 设置了 `isYCAutoOrientation` 属性
- [ ] 实现了 `viewWillLayoutSubviews` 和 `reloadUI()`
- [ ] 实现了 `prefersStatusBarHidden`
- [ ] 处理了左右安全区域（`leftSafeAreaHeight`、`rightSafeAreaHeight`）
- [ ] 处理了上下安全区域（`TopSafeAreaHeight`、`BottomSafeAreaHeight`）
- [ ] 导航栏高度根据状态栏动态计算
- [ ] 横屏时状态栏隐藏
- [ ] 添加了断点监听（如需要）
- [ ] 移除了断点监听（deinit）

## 常见适配场景

### 场景1：导航栏适配

```swift
// 导航栏高度动态计算
let navBarHeight = (self.isYCPortraitMode ? TopSafeAreaHeight : 0.0) + 44.0

// 导航栏位置
.position([.left: leftSafeAreaHeight(), .top: 0.0])
```

### 场景2：内容区域适配

```swift
// 内容区域要扣除导航栏和安全区域
.height("100%-\(navBarHeight)")
.top(navBarHeight)
.paddingLeft(leftSafeAreaHeight())
.paddingRight(rightSafeAreaHeight())
```

### 场景3：弹窗/浮层适配

```swift
// 弹窗居中，考虑安全区域
.width(300)
.height(400)
.position([
    .centerX: ycScreenWidth / 2,
    .centerY: ycScreenHeight / 2
])
```

### 场景4：底部按钮适配

```swift
// 底部按钮，考虑 Home Indicator
.height(50 + BottomSafeAreaHeight)
.bottom(0)
.paddingBottom(BottomSafeAreaHeight)
```

## 调试建议

1. 在模拟器中切换横竖屏测试
2. 测试不同 iPad 尺寸（9.7英寸、10.5英寸、12.9英寸）
3. 测试有刘海的设备（iPhone X 及以上）
4. 打印断点类型确认：`print(YCUIBreakPointTools.shared.currType)`
