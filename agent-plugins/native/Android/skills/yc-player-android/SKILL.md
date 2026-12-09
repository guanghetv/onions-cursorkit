---
name: yc-player-android
description: 当 Android 项目需要接入、使用或维护洋葱播放器 SDK，涉及 com.yangcong345.player:videoview、com.yangcong345.player:module、YCVideoView、VideoPackManager、IComponent、VideoPlayerHelper、VideoPlayerProvider、PlayerManager、PlayerModuleHelper、BusinessVideoPlayer、ModuleConfig、BusinessModules、VideoBuildParam、PluginConfigs 或 YC-PLAYER 源码时使用。
---

# YC Player Android

## 核心规则

把播放器当 SDK 使用，不要假设接入方项目已有播放器环境。先确认三件事：

1. 接入方使用的是核心播放器 `com.yangcong345.player:videoview`，还是还需要业务模块 `com.yangcong345.player:module`。
2. Application 是否已经完成 `VideoPlayerHelper.onCreate(...)` 初始化。
3. 页面是直接使用 `YCVideoView`，还是走 `ModuleConfig` + `BusinessVideoPlayer` 的业务播放器链路。

源码参考仓库：`YC-PLAYER`（按本机实际路径定位）。

## 依赖选择

- 只需要视频播放、基础控制、pack 扩展：接入 `com.yangcong345.player:videoview`。
- 需要 JSON/配置驱动的业务播放器、`ModuleConfig`、`PluginConfigs`、业务 pack：同时接入 `com.yangcong345.player:module`。
- 如果使用 version catalog，alias 名可以自定义；不要把 alias 名当作 SDK artifact 或源码 module 名。

## 接入步骤

1. 添加依赖：`com.yangcong345.player:videoview:<version>`，按需添加 `com.yangcong345.player:module:<version>`。
2. 初始化宿主基础能力：`ContextProvider`、`Preferences`、`OnionNetwork`、`ServiceFactory`、下载组件、Web URL 配置等，按接入方工程已有基础库方式处理。
3. 在 Application 阶段调用 `VideoPlayerHelper.onCreate(environment, enableDebug, provider)`。
4. 实现 `VideoPlayerProvider`，提供用户信息、客户端类型、版本、埋点、诊断、解码/投屏/YCM 等开关。
5. 页面中创建 `YCVideoView`，先 `bindHostLifecycle(lifecycle)`，再 `setUpAndPlay(videoInfo)`。
6. 使用 pack 时创建 `VideoPackManager(lifecycle, videoView)`，添加必要 pack 后调用 `build()`。
7. 使用业务模块时，构建 `ModuleConfig(BusinessModules(...), VideoBuildParam(...))`，交给 `PlayerModuleHelper` 和 `BusinessVideoPlayer.Builder()` 构建 pack，最后仍要构造 `YCVideoInfo` 并调用 `YCVideoView.setUpAndPlay(...)`。

## 必须保持的约束

- 调用 `PlayerManager.getProvider()` 前必须先执行 `VideoPlayerHelper.onCreate(...)`；`getProvider()` 内部是非空断言。
- `YCVideoView.setUpAndPlay(videoInfo)` 前必须先调用 `bindHostLifecycle(lifecycle)`。
- `VideoPackManager.build()` 要求存在实现 `IVideoTrackerService` 的埋点 pack；常规使用 `VideoTrackerPack`。
- `VideoPackManager.addVideoPack(..., immediately = true)` 会跳过正常排序，可能破坏依赖插入顺序。
- `BusinessVideoPlayer.Builder().build()` 负责根据 `ModuleConfig` 添加业务 pack，不负责自动开播。
- `ModuleConfig`、pack data、intent extras 如果跨 Activity 传递，需要保持可序列化和字段兼容。
- `BusinessModules` 的 module name 只使用 SDK 已支持的值，例如 `"study"`、`"simple"`；未知值通常不是可恢复错误。

## Pack 扩展原则

- 新 pack 实现 `IComponent`，在 `build(VideoPackManagerProxy)` 中拿 `videoView`、`packManager` 和业务数据。
- 通过接口做跨 pack 能力暴露，例如 `IVideoTrackerService`、`IVideoControlService`；不要强依赖具体实现类，除非源码已有同类写法。
- 根据依赖关系设置 `getInsertPriority()`，不要只按 UI 层级猜顺序。
- 在 `onComponentRemoved()` 中释放监听、订阅、View 引用和异步任务。
- 修改核心 pack、base pack、tracker、retry、watermark、lifecycle 行为时，按全局影响处理。

## 源码维护规则

- `YC-PLAYER/:player` 对应核心 artifact `videoview`。
- `YC-PLAYER/:module` 对应业务模块 artifact `module`。
- `:module` 默认依赖发布版 `com.yangcong345.player:videoview:${VERSION}`，不一定直接依赖本地 `project(":player")`；跨模块源码联调前先确认依赖方式。
- 修改网络接口时，遵循 `ServiceFactory`、`OnionNetwork`、缓存 header、加密 header 的既有模式。
- 修改 HLS、YCM、下载、缓存、投屏、混淆规则时，按 SDK 级兼容性处理，不要只验证单一页面。
- 遵循源码附近已有 Kotlin/RxJava 风格；除非周边已经是协程，否则不要主动改成协程。

详细 API、源码入口和示例见 [reference.md](reference.md)。

## 常见错误

- 只加 `module`，漏加或版本不一致的 `videoview`。
- 忘记 Application 初始化，导致 `PlayerManager.getProvider()` 崩溃。
- `setUpAndPlay` 早于 `bindHostLifecycle`。
- 新增 pack 时缺少 `VideoTrackerPack` 或破坏 pack 插入顺序。
- 把接入方自定义 alias、assets 目录名、源码 module 名、Maven artifact 名混为一谈。
- 假设 `PluginConfigs` 的 null 一定代表关闭；业务 module preset 可能会补默认值。

