# YC Player Android SDK 参考

## Artifact 与源码模块

播放器对外按 Maven artifact 接入：

- 核心播放器：`com.yangcong345.player:videoview:<version>`
- 业务模块播放器：`com.yangcong345.player:module:<version>`

源码参考仓库：`YC-PLAYER`（按本机实际路径定位）。

源码模块对应关系：

- Root `gradle.properties`: `VERSION=5.31.9`, `YC_PUBLISH_MODULE=player,module`
- `player/gradle.properties`：`GROUP_ID=com.yangcong345.player`, `ARTIFACT_ID=videoview`
- `module/gradle.properties`：`GROUP_ID=com.yangcong345.player`, `ARTIFACT_ID=module`
- `module/build.gradle.kts`：`implementation("com.yangcong345.player:videoview:${VERSION}")`

注意：接入方项目里的 `platformPlayer`、`playerModule` 之类名称通常只是 alias。判断真实依赖时，以 Maven coordinate 为准。

## 最小接入流程

Gradle 依赖示例：

```kotlin
dependencies {
    implementation("com.yangcong345.player:videoview:<version>")
    implementation("com.yangcong345.player:module:<version>") // 需要业务模块播放器时再加
}
```

Application 初始化示例：

```kotlin
val provider = object : VideoPlayerProvider {
    override fun getClientType() = ClientType.STUDENT
    override fun getUserId(): String = currentUserId
    override fun getVersionCode(): Int = versionCode
    override fun getVersionName(): String = versionName
    override fun getEnableYcmVideoFormat(): Boolean = true

    override fun sendPoint(eventKey: String, category: String, values: Map<String, Any>) {
        // 接入方埋点实现
    }

    override fun logApmInfo(category: String, eventPoint: String, content: String, remote: Boolean) {
        // 接入方日志实现
    }

    override fun traceNetError(url: String, map: Map<String, Any>) {
        // 接入方网络诊断实现
    }
}

VideoPlayerHelper.onCreate(environment, enableDebug, provider)
```

`VideoPlayerHelper.onCreate(...)` 会设置日志、环境 URL、`PlayerManager` provider，并异步初始化缓存、下载清理、HLS key 管理。

## 直接使用 YCVideoView

适用于普通播放器页面、短视频、作业/ToB 简化场景。

基本顺序：

```kotlin
val packManager = VideoPackManager(lifecycle, videoView)
packManager.addVideoPack(VideoTrackerPack::class.java)
packManager.addVideoPack(VideoControlPack::class.java)
packManager.build()

videoView.bindHostLifecycle(lifecycle)
videoView.setUpAndPlay(videoInfo)
```

关键约束：

- `setUpAndPlay(videoInfo)` 前必须先 `bindHostLifecycle(lifecycle)`。
- `VideoPackManager.build()` 前必须有实现 `IVideoTrackerService` 的 pack。
- `VideoPackManager` 初始化时会自动添加 `VideoTimePack`、`VideoRetryPack`、`WaterMarkPack`。
- `updateVideoInfo(videoInfo)` 用于更新播放信息，不等同于首次开播。
- `playUrl(url, videoId, position)` 可播放指定链接；加密视频需要正确传 `videoId`。

## 使用业务模块播放器

适用于由配置驱动的学习播放器、简单播放器、带业务插件矩阵的播放器。

核心对象：

- `BusinessModules(moduleName, param)`：业务模块名与业务参数。
- `PluginConfigs(...)`：控制弹幕、下载、答疑、分享、倍速、清晰度等插件开关。
- `VideoBuildParam(video, videoScene, startPosition, orientation, fullScreen, pluginConfigs)`：播放参数。
- `ModuleConfig(businessModules, videoBuildParam)`：业务播放器总配置。
- `PlayerModuleHelper`：解析 module 配置并生成 pack/video 参数。
- `BusinessVideoPlayer.Builder()`：把 `ModuleConfig` 绑定到 `VideoPackManager`。

常见流程：

```kotlin
val moduleHelper = PlayerModuleHelper()
moduleHelper.onCreate(config)

val packManager = VideoPackManager(lifecycle, videoView)
BusinessVideoPlayer.Builder()
    .setPlayerConfig(config)
    .setPackManager(packManager)
    .build()

val packParam = moduleHelper.getPackParam()
val topicId = packParam["topicId"]?.toString().orEmpty()
val video = moduleHelper.getVideoParam()?.video ?: error("missing video")
val videoInfo = YCVideoInfoHelper.buildVideoInfo(cbVideo = video, topicId = topicId)

packManager.build()
videoView.bindHostLifecycle(lifecycle)
videoView.setUpAndPlay(videoInfo)
```

`BusinessVideoPlayer.Builder().build()` 负责按 `ModuleConfig` 添加业务 pack，不会自动开播；最终仍要构造 `YCVideoInfo` 并调用 `YCVideoView.setUpAndPlay(...)`。模块名按 SDK 支持值传入，例如 `"study"`、`"simple"`。`PluginConfigs` 中的 null 不一定等于关闭，module preset 可能会补默认配置。

## YC-PLAYER 源码入口

核心 `:player` / `videoview`：

- `player/src/main/java/com/yangcong345/player/video/YCVideoView.kt`
- `player/src/main/java/com/yangcong345/player/video/IYCVideoView.kt`
- `player/src/main/java/com/yangcong345/player/video/YCVideoInfo.kt`
- `player/src/main/java/com/yangcong345/player/video/YCVideoInfoHelper.kt`
- `player/src/main/java/com/yangcong345/player/pack/base/VideoPackManager.kt`
- `player/src/main/java/com/yangcong345/player/manager/VideoPlayerHelper.kt`
- `player/src/main/java/com/yangcong345/player/manager/PlayerManager.kt`
- `player/src/main/java/com/yangcong345/player/manager/VideoPlayerProvider.kt`
- `player/src/main/java/com/yangcong345/player/service/VideoPlayerService.kt`
- `player/src/main/java/com/yangcong345/player/service/PlayerScheme.kt`

业务 `:module` / `module`：

- `module/src/main/java/com/yangcong345/player/module/BusinessModules.kt`: `ModuleConfig`, `BusinessModules`, `VideoBuildParam`, `PluginConfigs`
- `module/src/main/java/com/yangcong345/player/module/PlayerModuleHelper`
- `module/src/main/java/com/yangcong345/player/module/businessplayer/BusinessVideoPlayer.kt`
- `module/src/main/java/com/yangcong345/player/module/PlayerModuleFactory`
- 模块预设：`PlayerStudyModule`（`"study"`）和 `SimpleStudyModule`（`"simple"`）

Demo 示例：

- `app/src/main/java/com/yangcong345/ycplayer/application/DemoApplication.kt`
- `app/src/main/java/com/yangcong345/ycplayer/application/AppStartTaskManager.kt`
- `app/src/main/java/com/yangcong345/ycplayer/MainActivity.kt`
- `app/src/main/java/com/yangcong345/ycplayer/OnLineViewActivity.kt`
- `app/src/main/java/com/yangcong345/ycplayer/business/BusinessPlayerHelper.kt`
- Demo JSON assets 位于 `app/src/main/assets/playerModule/`

## Pack 架构

核心概念：

- Pack 实现 `IComponent`。
- `IComponent.build(VideoPackManagerProxy)` 会拿到 `videoView`、`packManager` 和 pack data。
- Pack 之间通过 `proxy.getVideoPack(SomeInterface::class.java)` 查找依赖。
- `getInsertPriority()` 控制插入顺序。
- `VideoPackManager` 会自动添加 `VideoTimePack`、`VideoRetryPack`、`WaterMarkPack`。
- `VideoPackManager.checkNecessaryVideoPack()` 要求存在 `IVideoTrackerService`（常规用法是 `VideoTrackerPack`）。

新增或修改 pack 时：

1. 先判断 pack 应该放在 App 业务代码、`:module`，还是核心 `:player`。
2. 选择插入优先级前，先检查依赖的上游 pack 和接口。
3. 除非调用方确实需要立即 build，且依赖顺序已经满足，否则避免使用 `immediately = true`。
4. 保持 `onComponentRemoved`、生命周期、返回键处理行为。
5. 确认传给 pack 的 data 是否会跨 Activity 序列化边界。

常见风险：

- `immediately = true` 会跳过统一排序，容易让依赖 control panel、tracker 或其他 pack 的功能失效。
- 重复添加同一个 component class 会被忽略。
- 在 pack 中持有 Activity/View/Disposable 时，必须在移除或销毁时释放。

## 网络、缓存、加密

重要源码位置：

- `VideoPlayerService`：播放器 API 与缓存/加密 header。
- `PlayerUrlConfig`：不同环境的 base URL。
- `HlsKeyManager`：HLS salt/key 路径。
- `VideoEncryptHelper`：ExoPlayer 加密播放路径。
- `VideoCacheHelper`、`VideoDownloadHelper`、`VideoCacheManager`：缓存/下载行为。
- 模块 pack service，例如 `BarrageService`、`VideoNoteService`、`WebInactiveService`。

模式：

- Retrofit service 使用 `ServiceFactory.newService(...)`。
- 保持 Onion network headers 和 cache strategy 的一致用法。
- 除非明确修改后端协议，否则保留 `params-style:encrypt`、`encryption_api_key` 等加密 header。
- 全局 HLS salt 使用 preferences；当前用户维度的 module 功能可能使用 `Preferences.getCurrent()`。
- `VideoPlayerHelper.refreshHlsSlat()` 建议在首页刷新、网络重连或登录态变化后按业务需要调用。

## ProGuard 与打包

发布或修改包名/类名前，检查：

- `YC-PLAYER/proguard-rules.pro`
- `YC-PLAYER/player` 和 `module` 中的 `consumerProguardFiles(rootProguardFile)`

不要随意移除 `-dontoptimize`；源码注释说明优化可能影响投屏能力。

## SDK 维护检查清单

- 修改 public class、data class、map key、module name 前，确认是否跨版本、跨 Activity 或跨 App 持久化使用。
- 修改 `VideoPlayerProvider` 默认行为前，确认旧接入方是否依赖默认值。
- 修改 `VideoPackManager`、基础 pack、tracker、retry、watermark 前，按全局行为回归。
- 修改 `:module` 依赖 `:player` 的方式前，确认发布、demo、本地联调三种场景都能工作。
- 修改网络、缓存、下载、HLS、YCM、投屏、ProGuard 时，至少覆盖在线播放、缓存播放、加密视频和生命周期切后台场景。

