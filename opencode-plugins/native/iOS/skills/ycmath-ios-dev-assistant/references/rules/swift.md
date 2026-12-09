# YCMath-iOS 项目规范 · Swift 版

> 在已读同目录 `common.md` 的前提下使用。写 **Swift** 时以本文件示例为准。  
> UI 细节另读 `../switchui/document.md`；完整可抄样板见 `../samples/ui-swift-best-practice.md`。

## 导入习惯

```swift
import Foundation
import UIKit
import SwitchUI              // 新建页面布局
import YCPlatformScreen      // 断点 / 安全区
import YCPlatformTools
import YCPlatformRouter      // 需要路由时
import YCPlatformNetwork     // CMD
import YCPlatformUIKits      // 通用 UI 组件
```

## UI 与布局

- 新建页面用 **SwitchUI**（`SStack` / `SRow` / `SColumn` / `SBlank`），**不要用 SwiftUI**
- **UI 写到一块（对齐 ArkTS）**：页面视觉结构集中在 `build()` 声明式树；子块用 `*Component()` 抽出也必须由 `build()` 组装。禁止把控件创建散落在多个生命周期 / `setupXxx` 里用 Frame 拼装。
- **新建页先抄样板间**：复制 `../samples/switchui-setting-list/` 下 `.swift`，只改路由/标题/数据等胶水点（见 `../samples/README.md`）
- 模板流程也可走专项 skill：`create-switchui-page`（仍以该样板间为骨架）
- 横竖屏：`isYCAutoOrientation` + `viewWillLayoutSubviews` 里 `reloadUI()`，处理 `leftSafeAreaHeight()` / `rightSafeAreaHeight()` / `TopSafeAreaHeight`

```swift
// ✅ UI 集中：createUI 只挂树；结构全在 build()
func createUI() {
    view.backgroundColor = .white
    let container = build()
    view.addSubview(container)
    container.layout(true)
    root = container
    bindData()
    bindAction()
}

func build() -> SContainer {
    SStack([
        contentComponent(),  // 内容
        navBarComponent(),   // 顶栏（仍属同一棵树）
    ])
    .width("100%").height("100%")
    // …
}
```

```swift
// ❌ 分散：各处 addSubview / 设 frame，不像 ArkTS build
func viewDidLoad() { setupNav(); setupList(); setupFooter() }
func viewWillAppear() { addTipLabel() }  // 又在别处插控件
```

尺寸习惯：

```swift
.width(iPad ? 100 : 80)
.height(50 * ScaleH)
.width("100%-20")
```

## 屏幕适配（Swift）

```swift
import YCPlatformScreen

let type = YCUIBreakPointTools.shared.currType
let orientation = YCUIBreakPointTools.shared.currOrientation

YCUIBreakPointTools.shared.addBreakPointChangeObserve(identifer: "key") { type in
    // fold / sm / pad_sm / pad_md / pad_lg
}

YCUIBreakPointTools.shared.addOrientationChangeObserve(identifer: "key") { type in
    // .landscape / .portrait
}

// 断点数值快捷转换（若工程已提供 BPoint）
let w = BPoint(type: type, fold: 44, sm: 36, pad_sm: 40, pad_md: 48, pad_lg: 56)
```

全局尺寸宏以工程内 `YCPlatformScreen` 定义为准（如 `ScaleW` / `ScaleH` / `iPad` / 安全区宏）。

## 网络请求（Swift CMD）

- 继承 `YCMathRequest`；路径不含 Host；Host 由 `YCNetWorkURLUtil` 管理
- 专项 skill：`create-http-command`

```swift
import YCPlatformNetwork

@objc class YCExampleCMD: YCMathRequest {
    private var userId: String?

    @objc public init(userId: String?) {
        self.userId = userId
        super.init()
    }

    @objc public override func requestUrl() -> String {
        "usercore/user/info"
    }

    public override func requestMethod() -> YTKRequestMethod {
        .POST
    }

    public override func requestArgument() -> Any? {
        var params: [String: Any] = [:]
        if let userId = userId { params["userId"] = userId }
        return params
    }
}
```

调用可与模块现状一致（completion 或 Rx / RAC）。

## 路由注册（Swift）

- 前缀：`ycmath://yangcong345.com/`
- 实现 `NSSwiftyLoadProtocol` + `YCRouterHandlerTargetProtocol`

```swift
@objc(YCExampleVC)
@objcMembers class YCExampleVC: UIViewController, NSSwiftyLoadProtocol, YCRouterHandlerTargetProtocol {

    static func swiftyInitialize() {}

    static func routePattern() -> String! { "examplePage" }

    public static func swiftyLoad() {
        SwiftyLoad.registerRouterClass(self)
    }

    @objc required init!(routeParameters parameters: [String: Any]!) {
        super.init(nibName: nil, bundle: nil)
        // 解析 parameters
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }
}

// 打开
YCUIRouterController.routeURL("ycmath://yangcong345.com/examplePage", withParameters: [:])
```

## 响应式

- 优先 **RxSwift**（与模块一致时可用 ReactiveCocoa）
- 订阅注意 `DisposeBag` / `[weak self]`

## AI SDK（Swift）

- 库：`YCPlatformAI` / `YCAISDK`；Swift 5.0；部分能力系统版本有门槛
- 用法以工程内现有调用与同目录 `full.md` §5 为准，改前先对照同模块封装

## 埋点

- 跟现有 Tracker / 数据上报封装走，字段与 H5 约定对齐；不要新造一套上报通道

## 本地存储 / 下载

- 优先平台已有封装（见同目录 `full.md` §12–13）；新增时复制同目录现有写法
