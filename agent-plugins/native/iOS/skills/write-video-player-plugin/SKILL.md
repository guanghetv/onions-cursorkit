---
name: write-video-player-plugin
description: >-
  Implements or modifies YCPlatformVideoPlugins player plugins and wires them
  through YCPlatformVideoBusiness (YCBusinessPlayerVC, modules). Use when the
  user mentions 播放器插件, YCPlatformVideoPlugins, VideoBusiness, 统一播放器,
  YCBusinessPlayerVC, addPluginClasses, loadDefaultPlugins, pluginWithBuilder,
  YCPlayerBusinessParamsBuilder, 屏幕独占, enterExclusiveScreenModeBy,
  exclusive screen, or Zeus/AV core player UI extensions.
---

# 编写洋葱中台播放器插件（YCPlatformVideoPlugins / VideoBusiness）

## 分层与职责

| 层 | Pod | 职责 |
|----|-----|------|
| 内核与插件协议 | `YCPlatformVideo` | `YCPlayerBasePlugin`、`YCPlayerPlugin`、`YCBasePlayerVC`、`YCPlayerService`、`YCPlayerConfig`、`YCPlayerContainer`、事件协议（见 `YCPlayerEvents.h`） |
| **插件实现** | **`YCPlatformVideoPlugins`** | 具体插件类：业务向在 `Classes/Business/`，基础控件在 `Classes/Basic/`；按功能分子目录（如 `Note/Plugin`、`Share/Plugin`） |
| 统一业务播放器 | **`YCPlatformVideoBusiness`** | `YCBusinessPlayerVC` 加载默认插件；各 `YCPlayer*Module`（如 `YCPlayerStudyModule`）用字符串类名注册插件；`YCPlayerBusinessUtils` 供主工程注入额外业务插件 |

调试时主工程 Podfile 常用 `:path` 指向本地仓库；改插件代码在 **VideoPlugins** 仓库，改「哪些场景加载哪些插件」在 **VideoBusiness**（或主工程里注册的 `addBusinessPluginsBlock`）。

## 改写 Pod 库功能：先看 Podfile，再进本地路径

1. 打开主工程根目录下的 **`Podfile`**，搜索目标 Pod 名（如 `YCPlatformVideoPlugins`、`YCPlatformVideoBusiness`）。
2. **若该行带 `:path => '...'`**：源码即在该路径（绝对或相对 Podfile 的目录），**直接在该目录对应的仓库里改**；改完后必要时执行 `pod install`，再编主工程验证。
3. **若只有版本号、没有 `:path`**：当前集成的是远端产物，要改库需先把该 `pod` 改成 `:path` 指向本机已克隆的仓库，再 `pod install`，之后同样只在本地路径里改。

不要假设库一定和主工程在同一父目录；**以 Podfile 里实际写的 `:path` 为准**。

## 开始任务前

1. **按上一节从 Podfile 解析真实本地路径**；常见名含 `YCPlatformVideoPlugins` / `YCPlatformVideoBusiness`（本地文件夹可能有 `2`、`3` 等后缀，以 `:path` 为准）。
2. **只改与需求相关的插件/模块**，保持与现有插件相同的语言（OC / Swift）、命名前缀 `YCPlayer`、目录结构。
3. **Swift 5.0**；若技能涉及 UI，可再拉取项目规范：`get_ycmath_project_rules`（ycmath MCP）。

## 插件实现要点

### 基类与协议

- 插件继承 **`YCPlayerBasePlugin`**（`YCPlatformVideo`），实现协议 **`YCPlayerPlugin`**（内含 `YCPlayerServcieEvents` 等）。
- 典型构造：`initWithPriority:pluginDesc:`（优先级影响责任链/事件顺序，数值越大通常越早或按框架约定排序，改前对照同类插件）。
- 运行时注入：`setConfig:service:container:name:` 之后可用 `self.config`、`self.service`、`self.container`（协议 optional weak）。
- 按需求实现 `YCPlayerServcieEvents` / `YCPlayerContainerEvents` / `YCCorePlayerEvents` / `YCPlayerPluginEvents` 等（均在 `YCPlayerEvents.h` 一带声明）。常见入口：`onServiceStart`、`onContainerDidLayout:`、播放进度/状态相关回调。

### Objective-C 插件骨架

```objc
#import "YCPlayerBasePlugin.h"
// 按需 #import "YCPlayerConfig.h" "YCPlayerService.h" "YCPlayerEvents.h"

@interface YCPlayerYourFeaturePlugin : YCPlayerBasePlugin <YCCorePlayerEvents>
@end

@implementation YCPlayerYourFeaturePlugin
- (instancetype)init {
    if (self = [super initWithPriority:100 pluginDesc:@"功能说明"]) { }
    return self;
}
// 实现协议方法…
@end
```

### 插件里的 UI

- **不要**在 Plugin 的 `.m` 里堆 `UILabel` / `UIButton` / 复杂布局；**拆成独立 `UIView`（或少量情况下的 VC）**，放在同功能目录的 **`View/`**（或 `Views/`）下，由插件只做 **创建、设置回调、`addSubview:`、随独占/生命周期移除**。
- 视图对外用 **属性 / `void (^)(void)` block / delegate** 把「用户操作」交给插件，插件再调 `YCPlayerService`、`exitExclusiveScreenMode` 等。
- 参考：`YCPlayerStudyReminderOverlayView`；交互题侧有 `YCVideoInteractiveView` 等。

### 业务逻辑与 ViewModel

- **不要**在 Plugin 里写大块业务判断、状态机、节流、接口解析与拼装；**尽量抽到 `*VM`**（或等价 `*Presenter`），放在同功能目录 **`VM/`** 下（OC：`YCPlayerFooVM.h/.m`，Swift：`class`/`struct`）。
- **Plugin 职责收窄为**：实现播放器协议回调、持有 `VM`、把事件转给 `VM`、根据 `VM` 结果驱动 `YCPlayerService` / `container` / 挂载 View。
- **VM 可承载**：时间点/开关是否触发、已触发标记与 `reset`、接口请求与是否 `addDynamicPlugin`、展示时长等配置；与 UI 无关的展示数据也可由 VM 提供给 View。
- 参考：`YCPlayerStudyReminderVM` + `YCPlayerBusinessStudyReminderPlugin`；`YCPlayerNoteBookVM` 等。

### Swift 插件骨架

- 类必须 **`@objc(YCPlayerYourFeaturePlugin)`** 暴露给运行时，因注册多使用 **字符串类名**。
- 继承 `YCPlayerBasePlugin`，按需遵循 `YCPlayerPluginEvents` 等（参考 `YCPlayerNoteBookPlugin`）。

```swift
import YCPlatformVideo

@objc(YCPlayerYourFeaturePlugin)
@objcMembers
final class YCPlayerYourFeaturePlugin: YCPlayerBasePlugin, YCPlayerPluginEvents {
    override init() {
        super.init()
        setPriority(100)
        setPluginDesc("功能说明")
    }
    // 实现协议…
}
```

### 全页行为、遮罩整页、与其它浮层互斥：用「屏幕独占」

当插件要 **盖住整个播放页**、**独占交互**、或 **避免与其它弹层同时出现** 时，不要只把 `UIView` 随手加到 `container` 上凑合；应走 **`YCPlayerService` 的屏幕独占 + `YCPlayerPlugin` 可选协议**，与交互题一致。

**参考主实现**：`YCPlayerBusinessInteractivePointPlugin.m` 中 **`#pragma mark - Handle Exclusive Screen Mode`**（弹出交互题 / 长题解析 / 分支视频等：进入栈 → 铺满展示 → 退出栈恢复播放与手势）。

**1. `YCPlayerService`（`YCPlayerService.h`）**

- **屏幕层队列**：`- enterExclusiveScreenModeBy:tag:` / `- exitExclusiveScreenModeBy:tag:`  
  `tag` 用 **`NS_ENUM`** 区分同一插件内多种全页态（交互题、解析图、确认框等）。
- **事件链独占**（常与进度类事件配合）：`- enterExclusiveModeBy:event:isIntercepted:` / `- exitExclusiveModeBy:event:isIntercepted:`  
  交互题在 `onPluginPushInStackWithTag:` 里对 **`onPlayerBoundaryTimeTrigger:`** 等 `SEL` 做 `enterExclusiveModeBy`，避免栈内重复触发；在 `onPluginPopUpStackWithTag:` 里 **`exitExclusiveModeBy`** 恢复事件链。

**2. `YCPlayerPlugin`（`YCPlayerPlugin.h`）中与独占屏幕相关 optional 方法**

| 方法 | 作用 |
|------|------|
| `getPluginExclusiveScreenPriorityWithTag:` | 返回 `@{ @"priority", @"location", @"visible" }`；全页覆盖常用 `YCPlayerScreenLocationAll`，`priority` 用 `YCPlayerContainerEventPriority*` 与业务重要程度对齐 |
| `onPluginPushInStackWithTag:` | 进入屏幕栈前的预处理（如 `enterExclusiveModeBy` 掐断某类播放器事件） |
| `onPluginEntryCallStackWithTag:` | **真正占屏**：展示全页 UI、必要时 `realPauseToPlay:`、`hideStatusBar`、`disableCurrGesture`；若条件已失效返回 **NO** |
| `onPluginQuitCallStackWithTag:` | **退出占屏**：移除/隐藏 UI、`enableCurrGesture`，按业务决定是否 `resumeToPlay` |
| `onPluginPopUpStackWithTag:` | 栈弹出扫尾（如 `exitExclusiveModeBy` 恢复事件转发） |

**3. 典型调用顺序（与交互题一致）**

需要展示时：`[self.service enterExclusiveScreenModeBy:self tag:YourTag]` → 框架依次回调 **Push → Entry**；收起时：`exitExclusiveScreenModeBy:tag:` → **Quit → Pop**。

**4. 实现前**

对照 `YCPlayerBusinessInteractivePointPlugin` 里 **同一 `tag` 在 Entry / Quit 中成对** 处理 UI 与播放状态，避免漏 `exit` 导致手势或进度事件永久被占。

## 把插件挂进「统一播放器」

### 全局默认（所有业务播放器共用）

在 **`YCBusinessPlayerVC.load`** 里 **`loadDefaultPlugins([...])`** — 仅适合极少数全局插件（已有如 `YCPlayerBusinessInfoPlugin`）。

### 按学习等业务模块

在对应 **`YCPlayer*Module`** 的 `loadParams`（或等价方法）中：

- **`rootVC.addPluginClasses([...])`**：无参构造、按类名字符串批量注册。
- **`rootVC.addCustomPlugin(withName: "...")`**：需要单独实例化或 Swift 插件时常用。

参考：`YCPlayerStudyModule.swift` 中的插件列表顺序即业务默认组合。

### 依赖接口的「延迟挂载」：在插件内实现 `pluginWithBuilder:`（推荐）

**不要**在 `YCPlayer*Module` / 主工程里先请求接口再 `addDynamicPlugin`。**应像 `YCPlayerAIQAPlugin` 一样**：插件 **类名**仍出现在 `addPluginClasses`（或等价列表）中，由运行时对 `YCPlayerEventsProxy` 转发 **`+pluginWithBuilder:`**（协议 **`YCPlayerBuildBusinessParamsProtocol`**，定义在 `YCPlayerBuildBusinessParams.h`）。

- **触发时机**：`YCBusinessPlayerVC.play(video:startTime:)` 里 `buildPluginsBlk` 会依次 `pluginWithBuildParams:instances:` 与 **`pluginWithBuilder:`**（见 `YCBusinessPlayerVC` 中 `pluginsProxy.perform(Selector("pluginWithBuilder:"), with: self.builder)`）。
- **典型写法**：在插件 `.m` 末尾增加 **Category**，实现 `+ (void)pluginWithBuilder:(YCPlayerBusinessParamsBuilder *)builder`：内部发请求（CMD / RAC 等），在 **主线程** 根据返回值若需要再执行  
  `[builder.player addDynamicPlugin:[[YourPlugin alloc] init]]`（或带参构造）。失败或未开启则 **不添加实例**。请求与解析逻辑可下沉到 **`*VM` 的类方法**（如 `YCPlayerStudyReminderVM addStudyReminderPluginIfNeededWithBusinessBuilder:`），Category 内一行转发即可。
- **列表里只有 Class**：未走默认 `alloc init` 进 `instances` 的插件，应 **不要** 再通过 `+pluginWithBuildParams:instances:` 往 `instances` 里塞自己；仅依赖 `pluginWithBuilder:` 异步挂载即可。
- **去重**：`addDynamicPlugin` 前可用 `[builder.player.service getPluginByClassName:@"YourPluginClassName"]` 判断是否已存在。
- **CMD 位置**：与插件同库时，CMD 放在 **VideoPlugins** 该功能目录下即可；subspec 需声明 **`YCPlatformNetwork`**、**`YCPlatformVideoBusiness`**（用到 `YCPlayerBusinessParamsBuilder`）等依赖。

参考实现：`YCPlayerAIQAPlugin.m` 中 `+pluginWithBuilder:`；学习提醒：`YCPlayerBusinessStudyReminderPlugin` + `YCStudyReminderUserCMD`。

### 主工程侧追加（不改 VideoBusiness 仓库时）

**`[YCPlayerBusinessUtils addBusinessPluginsBlock:^NSArray<YCPlayerBasePlugin *> *(...) { ... }]`**  
在 block 里根据参数返回额外插件实例数组（类型见 `YCPlayerBusinessUtils.h` 的 `HandleBusinessPluginsBlk`）。

## Podspec 与文件位置

`YCPlatformVideoPlugins.podspec` 用 **subspec + `source_files`** 收录源码。新增插件文件须落在 **已有 subspec 已覆盖的目录**，或同步改 podspec；否则 `pod install` 后编译找不到文件。

默认常包含 `Business/All` 与 `Basic/All`；具体路径打开当前仓库的 `.podspec` 核对。

## 自检清单

- [ ] 类名与 `@objc` 与注册字符串 **完全一致**。
- [ ] 可见 UI 已拆成 **独立 View**（或专用 VC），插件内无大块手写布局。
- [ ] 业务判断与状态尽量在 **VM**，插件以 **转发与接线** 为主。
- [ ] 依赖仅通过各 Pod 公开头文件 / module，避免引用主工程类（跨层依赖用协议、BusinessUtils block、或下沉到 BusinessInterfaces）。
- [ ] 修改插件列表后，确认 **模块/场景** 是否都应加载（避免测试场景漏注册）。
- [ ] 全页/独占需求已走 **`enterExclusiveScreenModeBy:tag:`** 及 **`YCPlayerPlugin` 独占屏幕协议**，并对照交互题插件成对 **enter/exit**。
- [ ] 本地验证：`pod install` 后编 **带 dev_pods 的 target**（如 YCMath-Test）。

## 延伸阅读（按需打开）

- 同类插件：同一功能目录下的 `*Plugin.m` / `*Plugin.swift`。
- 业务入口：`YCBusinessPlayerVC.swift`、`YCPlayerStudyModule.swift`。
- 延迟挂载范例：`YCPlayerAIQAPlugin.m`（`pluginWithBuilder:`）、`YCPlayerBusinessStudyReminderPlugin.m` + `YCPlayerStudyReminderVM`。
- 屏幕独占范例：`YCPlayerBusinessInteractivePointPlugin.m`（`Handle Exclusive Screen Mode`）、`YCPlayerService.h`（UI 独占屏幕 / 事件独占）。
- 事件全集：`YCPlatformVideo` 内 `YCPlayerEvents.h`、`YCPlayerPlugin.h`、`YCPlayerBasePlugin.h`。
