# YC Switch Controller SDK 参考

## Artifact 与源码模块

源码参考仓库：`ycswitchcontroller`（按本机实际路径定位）。源码模块：

- `:switch_controller`：SDK library。
- `:app`：demo。

源码版本来自根 `gradle.properties`：`VERSION=3.1.1`。接入方常见依赖 alias 为 `coreSwitchController`，Maven coordinate 常见形式为：

```kotlin
implementation("com.yangcong345.platform:switch_controller:<version>")
```

README 中的旧版本示例可能滞后；集成时以发布仓、version catalog 或源码 `VERSION` 为准。

## 接入初始化

依赖能力：

- `ContextProvider.setApplication(...)`
- `ServiceFactory.setBaseUrl(...)`
- `OnionNetwork.setInterceptorProvider(...)`，至少要有缓存拦截能力，因为 SDK 使用 `OnionNetwork.CACHE` header 和 `CacheStrategy`。

Application 初始化形状：

```kotlin
SwitchController.init(
    isDebug = isDebug,
    api = baseApiUrl,
    refreshTime = 10 * 60L * 1000,
    switchProvider = object : SwitchProvider {
        override fun getUserId(): String = userId
        override fun getOmvd(): String = omvd
        override fun getAppVersionCode(): Int = versionCode
    }
)
```

`SwitchController.init(...)` 只生效一次。`api` 传给 `ServiceFactory.newService(Api::class.java, SwitchController.mApi)`，接口为：

```kotlin
@GET("/backend_config/configByKey")
suspend fun requestSwitch(
    @Query("topicKey") topicKey: String,
    @Header(OnionNetwork.CACHE) strategy: Int
): BaseResponse
```

`refreshTime` 单位是毫秒，默认值为 `10 * 60L * 1000`。源码注释里有“60秒”字样，但以代码数值为准。

## SwitchManager.createSwitch

签名：

```kotlin
fun createSwitch(
    topicKey: String,
    isRefresh: Boolean = false,
    refreshTime: Long = SwitchController.refreshTime
): SwitchV2
```

语义：

- `topicKey` 是配置平台的大配置 key，例如 `SwitchManager.SWITCH_ANDROID`（值为 `"switchAndroid"`）。
- `SwitchManager` 内部按 `topicKey` 缓存 `SwitchV2`。
- 同一个 `topicKey` 已创建过时，直接返回旧实例，后续传入的 `isRefresh`、`refreshTime` 会被忽略。
- 新建 `SwitchV2` 时会立即以 `CacheStrategy.REMOTE_FIRST` 拉一次远端。
- `isRefresh = true` 时，首次自动刷新延迟约 `60_000L`，之后按 `refreshTime` 间隔刷新。

示例：

```kotlin
SwitchManager.createSwitch(SwitchManager.SWITCH_ANDROID, true)
    .registerSingle("featureConfig", object : SwitchDataCallback<FeatureConfig>(FeatureConfig::class.java) {
        override fun onResult(t: FeatureConfig) {
            // 使用配置
        }

        override fun onFail(t: Throwable) {
            // 兜底策略
        }
    })
```

## registerSingle / registerSticky / requestSingle

`registerSingle(key, callback)`：

- 注册子配置 `key`，例如 `"x5Download"`、`"videoConfig"`。
- 默认 `callback.single = true`。
- 成功分发或错误分发后会自动从回调 map 移除。
- 如果内存已有结果，优先分发内存数据；否则触发请求。

`registerSticky(key, callback)`：

- 会把 `callback.single = false`。
- 每次刷新成功后都可能再次回调。
- 业务生命周期结束时调用 `unRegister(key)`。

`requestSingle<T>(key)`：

- `suspend inline` API，内部使用 `runBlocking(Dispatchers.IO)` 等待一次结果。
- 不建议在主线程或敏感路径随意调用；优先使用回调或在明确协程上下文中封装。

回调线程：

- `dispatchAll` / `dispatchAllErr` 通过 `Dispatchers.Main` 分发。
- `onResult` / `onFail` 可以按主线程回调处理 UI，但耗时逻辑仍应切线程。

缺失 key：

- `content` 中不存在对应子配置 key 时，debug 下 toast：`开关SDK key:...`。
- 通常不会触发 `onFail`；`registerSingle` 仍会在 `finally` 中被移除。

## MoreConfig 字段

数据模型：

```kotlin
open class BaseResBean(var moreConfig: MoreConfig?)

data class MoreConfig(
    val blackDetail: List<SwitchDetail>?,
    val whiteDetail: List<SwitchDetail>
)

data class SwitchDetail(
    val userIds: List<String>?,
    val omvds: List<String>?,
    val appVersion: Version?,
    val osVersion: Version?,
    val brands: List<String>?,
    val models: List<String>?,
)

data class Version(
    val compare: Compare?,
    val equal: List<Int>?
)

data class Compare(
    val version: Int?,
    val condition: String?
) {
    companion object {
        const val MORE = "more"
        const val LESS = "less"
    }
}
```

字段含义：

- `blackDetail`：黑名单规则，可空。
- `whiteDetail`：白名单规则，模型非空，服务端 JSON 应提供。
- `userIds`：匹配 `SwitchProvider.getUserId()`。
- `omvds`：匹配 `SwitchProvider.getOmvd()`。
- `appVersion.equal`：精确匹配 `SwitchProvider.getAppVersionCode()`。
- `appVersion.compare`：`condition = "less"` 表示 `<= version`；其它值（包括 `"more"`、空值、未知字符串）都会走 `>= version` 分支。
- `osVersion.equal`：精确匹配 `Build.VERSION.SDK_INT`。
- `osVersion.compare`：同样只有 `"less"` 表示 `<= version`，其它值走 `>= version` 分支。
- `brands`：精确匹配 `Build.BRAND`。
- `models`：精确匹配 `Build.MODEL`。

注意：

- 版本使用 `versionCode: Int`，不是 `"7.53.0"` 这类版本名字符串。
- `brands`、`models` 是精确字符串匹配，不会自动大小写归一。
- `Compare.version == 0` 时 compare 分支不参与；`version == null` 不会被 `checkCompareNotNull` 过滤，源码会按 `version ?: 0` 参与比较。
- JSON 中未知字段会被 Gson 忽略，例如样例里的 `osVersions` 不会生效，正确字段是 `osVersion`。

## MoreConfig 使用方式

业务配置类推荐继承 `BaseResBean`：

```kotlin
class FeatureConfig(
    val open: Boolean,
    moreConfig: MoreConfig?
) : BaseResBean(moreConfig)
```

业务在 `onResult` 中自行应用命中结果：

```kotlin
override fun onResult(config: FeatureConfig) {
    var open = config.open
    when (SwitchManager.changeResFromDetail(config.moreConfig)) {
        SwitchDetailType.BLACK -> open = false
        SwitchDetailType.WHITE -> open = true
        SwitchDetailType.DEFAULT -> Unit
    }
}
```

`SwitchManager.changeResFromDetail(moreConfig)` 规则：

- 先判断 `blackDetail`，命中返回 `BLACK`。
- 再判断 `whiteDetail`，命中返回 `WHITE`。
- 都未命中返回 `DEFAULT`。
- SDK 只返回命中类型，不会自动修改业务字段。

`checkHit` 实现细节：

- 单个 `SwitchDetail` 中配置的多个显式字段通常按“都要满足”理解，但源码对 compare 分支有特殊行为。
- 同一个字段列表内是“任一命中”，例如多个 `userIds`。
- `appVersion.compare` / `osVersion.compare` 如果单独配置且未命中，不会立刻 `return false`；后续 `brands`、`models` 等字段仍可能把当前条规则改为命中。
- 多个 `SwitchDetail` 不是可靠的简单 OR；源码中某条规则遇到部分非空字段不匹配时会提前 `return false`，可能不再检查后续条目。
- 配置多人、多设备、多版本时，优先放进同一条 `SwitchDetail` 的列表字段中。

## 缓存与刷新语义

- `SwitchV2` 构造时立即 `REMOTE_FIRST` 请求。
- `mResMap` 保存最近一次成功返回的 `content`。
- `registerSingle` 默认请求策略是 `LOCAL_ONLY`；若内存已有数据，直接分发内存。
- 如果从未成功请求过，即使传入 `LOCAL_ONLY`，`getStrategy` 也会改为 `REMOTE_FIRST`。
- 请求失败会重试一次；第二次仍失败后才分发 `onFail`。
- `SwitchController.mApi` 为空或当前已有请求进行中时，`getServiceData` 直接返回，不会回调。

## 源码入口

- `switch_controller/src/main/java/com/yangcong/switch_controller/SwitchController.kt`
- `switch_controller/src/main/java/com/yangcong/switch_controller/SwitchManager.kt`
- `switch_controller/src/main/java/com/yangcong/switch_controller/SwitchV2.kt`
- `switch_controller/src/main/java/com/yangcong/switch_controller/data/BaseResponse.kt`
- `switch_controller/src/main/java/com/yangcong/switch_controller/listener/SwitchDataCallback.kt`
- `switch_controller/src/main/java/com/yangcong/switch_controller/service/Api.kt`
- Demo 初始化：`app/src/main/java/com/yangcong345/platform/ycmath_platform_android/application/MainApplication.kt`
- Demo 使用：`app/src/main/java/com/yangcong345/platform/ycmath_platform_android/activity/MainActivity.kt`
- MoreConfig 样例：`app/src/main/assets/moreConfig.json`

## SDK 维护检查清单

- 修改 `SwitchController.init(...)` 前，确认单次初始化语义和旧接入方调用方式。
- 修改 `createSwitch(...)` 前，确认 `topicKey` 缓存、首次参数锁定、自动刷新行为。
- 修改 `SwitchV2` 分发逻辑前，确认 `registerSingle` 自动移除、`registerSticky` 持续回调、主线程分发。
- 修改 `MoreConfig` / `SwitchDetail` / `checkHit` 前，确认黑白名单优先级、多维度命中、多条规则提前返回语义。
- 修改网络与缓存策略前，确认 `OnionNetwork.CACHE`、`CacheStrategy.REMOTE_FIRST` / `LOCAL_ONLY` 的行为。
- 不在文档或提交中复述私服凭据、测试账号等敏感信息。
