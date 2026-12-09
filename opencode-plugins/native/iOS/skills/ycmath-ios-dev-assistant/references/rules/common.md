# YCMath-iOS 项目规范 · 公共（语言无关）

> 写任何代码前先读本文件。再按语言读同目录 `swift.md` 或 `objc.md`。  
> 完整原始快照（未拆分）：同目录 `full.md`（仅排查遗漏时按需翻）。

## 1. 总则

- **语言**：新增业务以 **Swift 5.0** 为主；存量 OC 可继续维护，**不主动**把大块 OC 整体翻成 Swift
- **OC→Swift（仅用户明确要求）**：按 `ycmath-ios-dev-assistant/SKILL.md`「OC→Swift 模块转换」执行；**UI 必须用 SwitchUI 重新仿写**（以 OC 为行为规格，禁止 Frame/Yoga 逐行翻译成 Swift）；共用 CMD/Model 可暂留 OC
- **模块化**：优先中台 `YCPlatform*`；能用平台库不直连第三方；能用已有工具不重复造轮子
- **最低版本**：iOS 11.0（个别能力如姿态识别等以对应 SDK 标注为准）
- **注释（强制）**：中文、精炼一两行；**本次新增/改动的代码**中，每个类、每个枚举（含每个 case）、每个方法、每个变量（含属性与局部量）均须有说明用途的注释；不为了「演示」加日志；不改无关已有代码的注释风格去整文件刷注释
- **编译（强制）**：任务交付前须校验本次改动可编译；报错先修再交付（详见 `ycmath-ios-dev-assistant/SKILL.md`「编译校验」）

## 2. UI 选型

| 场景 | 选型 |
|------|------|
| **新建 Swift 页面** | **SwitchUI**（禁止 SwiftUI） |
| **维护/扩展 OC 页面** | Frame 或 YogaKit（与周边一致） |
| **OC→Swift 转换（用户明确要求）** | 新页 **SwitchUI 仿写**；勿在 Swift 里平移 Frame/Yoga |
| 横竖屏 / 多尺寸 | `YCPlatformScreen` 断点 + 安全区 |

### SwitchUI：UI 写到一块（对齐鸿蒙 ArkTS）

像 ArkTS 的 `build()` 一样，**页面 UI 结构集中在一棵声明式树上**，不要拆散到生命周期各处手搓。

| 要求 | 说明 |
|------|------|
| **唯一入口** | 视觉结构只从 `build()`（及被它调用的 `*Component()`）长出来 |
| **允许拆分** | `navBarComponent()` / `listComponent()` 等，但必须仍由 `build()` 组装，读起来仍是「一块 UI」 |
| **禁止分散** | 禁止在 `viewDidLoad` / `viewWillAppear` / 多个 `setupXxx` 里各自 `addSubview`、设 frame、拼控件 |
| **绑定归绑定** | `bindData` / `bindAction` 只做数据与事件，不新建布局树 |
| **刷新** | `reloadUI` 只改锚点属性后 `layout(true)`，或整树 `build()` 重建；不在树外再插零散控件 |
| **横屏可滚（强制）** | 纵向平铺的主内容区须 `.scrollType(.scrolly)`（或等价滚动），避免横屏裁切；对标设置页 |
| **百分比尺寸一次减法** | `.height/.width("100%-N")` 只支持一次减法；多块固定区先相加再写，如 `"100%-\(Float(navH + bottomH))"`，禁止 `"100%-a-b"` |
| **SRow 居中须写 alignContent** | `SRow` 默认居左；UI 要横向居中时必须 `.alignContent(.center)`，不能省略（勿用 `justifyContent` 当横向居中） |
| **VC 内 View 抽离** | 成块 UI（区块/卡片/状态面板/弹框等）落到模块 `View/` 独立类；VC 只组装与绑定，勿堆整页叶子树 |
| **样板间** | 新建页先复制 `../samples/switchui-setting-list/` 骨架，只改业务差异（胶水编程） |

细节见 `../samples/README.md`、`../samples/switchui-setting-list/`。

断点类型（两语言共用概念）：

| `YCBreakPointType` | 含义 |
|--------------------|------|
| `fold` | 手机横屏 |
| `sm` | 手机竖屏 |
| `pad_sm` | Pad 竖屏小 |
| `pad_md` | Pad 竖屏中 |
| `pad_lg` | Pad 横屏大 |

## 3. 能力与库对照

| 能力 | 推荐库 / 入口 |
|------|----------------|
| 屏幕适配 | `YCPlatformScreen` / `YCUIBreakPointTools` |
| 工具集 | `YCPlatformTools` |
| UI 组件 | `YCPlatformUIKits` |
| 网络 | `YCPlatformNetwork`，业务 CMD 继承 `YCMathRequest`；Host 前缀见 `YCNetWorkURLUtil` |
| 路由 | `YCPlatformRouter`；App 内前缀 `ycmath://yangcong345.com/` |
| 用户信息 | `YCPlatformDataShared`（`YCUserInfoModel` / `YCUserManager`） |
| AI | `YCPlatformAI` / `YCAISDK` |
| 响应式 | OC → ReactiveCocoa；Swift → RxSwift（也可 RAC，与模块现状一致） |
| 图片资源 | 跟现有模块同一套加载方式，不新造轮子 |

## 4. 代码约定

- 类名业务前缀 **`YC`**
- 只改任务相关文件；目录与邻近模块一致（`VC/`、`VM/`、`Model/`、`CMD/`、`HttpCommands/` 等）
- 闭包 / block 注意循环引用（Swift `[weak self]`，OC `weakify/strongify` 或 `__weak`）
- **改库必须切本地 path（强制）**：凡改动到 CocoaPods / 中台库源码，必须同步把主工程根 `Podfile` 里对应库从版本号改为 `:path => '…'` 本地加载；禁止只改 `Pods/` 缓存或只改库仓库却不改 `Podfile`。若 `Podfile` 已是 `:path`，直接改 path 指向的本地源码即可。写法对标：`pod 'YCPlatformDataTrack', :path =>'/Users/swain/Documents/Company_Project/YangCong/YCPlatform/YCPlatformDataTrack'`。只切本次改到的库；交付须说明是否需 `pod install`。细则见上级 `SKILL.md`「改库与 Podfile 本地 path」。
- 注释与编译要求见 §1 总则；助手流程见上级 `SKILL.md`

## 5. 最小场景清单（按需打开语言分册）

| 要做的事 | 再读 |
|----------|------|
| 新建 Swift 页 / SwitchUI | **复制** `samples/switchui-setting-list/` |
| 新建/改 CMD（GET） | **复制** `samples/http-cmd-get/` |
| 新建/改 CMD（POST） | **复制** `samples/http-cmd-post/` |
| H5 桥 / RBusiness | **复制** `samples/h5-bridge-rbusiness/` 进现有五类之一 |
| 底部弹框 | **复制** `samples/bottom-alert-select/`（基类 `YCBottomAlertBaseView`） |
| 中间弹框 | **复制** `samples/center-alert-form/`（基类 `YCCommonCenterAlertBaseView`） |
| 断点适配 | 对应语言分册 § 屏幕 + skill `add-breakpoint-adaptation` |
| 工具类 API 大全 | `rules/full.md` **按节跳读**（禁止通读） |
