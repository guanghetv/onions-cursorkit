---
name: onion-core-utils
description: >-
  洋葱 Android coreUtils / ycutils / utils 基础工具库使用约定。Use when working with
  com.yangcong345.platform.utils, CommonUtils, Mapper, UriUtil, PadUtil,
  FileUtil, FileIOUtil, FileCacheUtil, ImageUtils, ConvertUtils, TimeUtils,
  CountDownManager, ThreadUtils, LogUtils, catchException, platform.utils.ext,
  TimeMonitorManager, or general Android utility code.
---

# 洋葱基础工具库（coreUtils / ycutils）

## 适用范围

使用 `com.yangcong345.platform.utils` 包下工具类或扩展方法时应用本 skill。它覆盖基础工具、数据转换、URI、文件、图片、时间、线程、Pad 适配和轻量 UI 扩展。

常见 import：

```kotlin
import com.yangcong345.platform.utils.CommonUtils
import com.yangcong345.platform.utils.Mapper
import com.yangcong345.platform.utils.UriUtil
import com.yangcong345.platform.utils.PadUtil
import com.yangcong345.platform.utils.FileUtil
import com.yangcong345.platform.utils.ImageUtils
import com.yangcong345.platform.utils.LogUtils
import com.yangcong345.platform.utils.ThreadUtils
import com.yangcong345.platform.utils.ext.visible
import com.yangcong345.platform.utils.ext.gone
import com.yangcong345.platform.utils.ext.dp2px
import com.yangcong345.platform.utils.ext.toPx
```

注意边界：

- `com.yangcong345.platform.utils`：基础工具库，本 skill 负责。
- `com.yangcong345.platform.system_utils`：设备、系统网络状态、Activity 栈、App 常量，使用 `onion-system-utils`。
- `com.yangcong345.platform.net`：Retrofit、HTTP Header、缓存策略，使用 `onion-network`。
- `com.yangcong345.platform.preferences`：偏好存储，使用 `onion-preferences`。

不要把 `coreUtils` 和 `coreSystemUtils` 混成一个概念。

## 初始化和依赖

`ycutils` 内部依赖 `ContextProvider.getApplication()`。当前项目真实初始化通常在 `Application.onCreate()` 中：

```kotlin
ContextProvider.setApplication(this)
```

不要照抄旧文档里的 `ContextProvider.init(...)`，除非当前项目实际依赖的 `context_provider` 版本确实提供该 API。

不要在 skill 或示例中写 Maven 仓库账号、密码、内网地址或固定版本号。依赖版本和仓库配置以当前项目已有 Gradle 配置为准。

## 数据转换和 Map 读取

简单 JSON 转换可用 `platform.utils.ext`：

```kotlin
val json = data.toJson()
val entity = json.toEntity<PageData>()
val list = json.toEntityList<Item>()
val body = mapOf("id" to id).toRequestBody()
```

从嵌套 `Map` / `List` 中取值时，优先使用 `Mapper`，不要继续扩散 `CommonUtils.getStringFromMap`、`getMapFromMap` 这类旧写法。

```kotlin
val name = Mapper.from(data).to("user", "name").optString("")
val firstId = Mapper.from(data).to("items", 0, "id").optLong(0L)
val config = Mapper.from(data).to("config").optMap(emptyMap<String, Any>())
```

`Mapper.get*()` 会在路径错误或类型不匹配时抛异常；业务容错场景使用 `opt*()` 并给默认值。只有数据结构必须正确、错误应暴露时才使用 `get*()`。

`CommonUtils` 仍可用于少量历史通用方法，如 `dip2px`、`getDevicePoint`、`json2Map`、`json2List`。新增代码如果是强类型 JSON，优先使用 Gson/Moshi/Retrofit 的类型模型或 `toEntity` 扩展，避免长期维护 `Map<String, Any>`。

## URI 处理

URL query 拼接和替换使用 `UriUtil`，不要手写字符串拼接：

```kotlin
val url = UriUtil.addQuery(rawUrl, "from", from)
val replaced = UriUtil.addOrReplaceQuery(url, mapOf("userId" to userId))
val contains = UriUtil.isQueryContainsKey(url, "token")
```

项目启动时会把洋葱域名加入 `UriUtil.hostList`：

```kotlin
UriUtil.addHost(arrayListOf(AppConfig.BASE_H5_URL, AppConfig.BASE_TEACHER_HTTPS_H5_URL))
```

`UriUtil` 对洋葱域名使用 `Uri.Builder` 处理编码；非洋葱域名、包含 `#` 的 URL 会走旧字符串逻辑。涉及 H5 hash 路由、已编码参数、三方 URL 时，改动前要确认预期编码行为。

## Pad 和 UI 扩展

Pad 判断和边距适配：

```kotlin
if (PadUtil.isNeedHandlePad(requireContext())) {
    PadUtil.addLeftRightMargin(requireContext(), binding.content)
}
```

注意 `PadUtil.getScreenWidth(context)` 内部会把 `context` 转成 `Activity`；调用时传入 `Activity` 或来自页面的 context，不要传纯 Application context。

常用 View 扩展：

```kotlin
binding.loading.visible()
binding.empty.gone()
binding.title.leftMargin = 16f
binding.banner.customHeight = 120f
```

约定：

- `visible()` / `gone()` / `invisible()` 适合普通 View 状态切换。
- `customWidth`、`customHeight`、`leftMargin` 等要求 `layoutParams` 是 `ViewGroup.MarginLayoutParams`；不确定布局类型时先检查。
- 页面点击事件默认使用 `interceptClick` 防快速重复点击，不要直接新增 `setOnClickListener`；只有需要连续点击、长按、拖拽/滑动联动或第三方 API 强制要求原生 listener 时，才允许例外并在代码旁说明原因。
- Compose 页面不要引入这些 View 扩展，使用 Compose 状态和 Modifier。
- XML / View 页面 dp 转 px 优先使用项目已有 `toPx()` / `dp2px` 等扩展，不要在页面里新增局部 `Int.dp()`、`Float.dp()` 扩展。

## 文件、缓存和图片

文件路径和文件操作：

```kotlin
val file = FileUtil.getFileByPath(path)
val exists = FileUtil.isFileExists(file)
FileUtil.createOrExistsDir(dir)
FileUtil.delete(file)
```

文件 IO、压缩、图片处理可能耗时，不能直接放在主线程大文件处理里。需要权限或相册写入时，先使用 `onion-permissions` 确认 Android 版本差异。

文件缓存：

```kotlin
FileCacheUtil.load(context, fileUrl)
val file = FileCacheUtil.getFile(context, fileUrl)
val exists = FileCacheUtil.exists(context, fileUrl)
```

`FileCacheUtil` 通过系统 `DownloadManager` 下载到 `externalFilesDir("cache")`，并且只允许 WiFi 下载。它适合静态资源预缓存，不适合需要鉴权 Header、进度展示、失败重试或精细网络策略的下载任务。

图片工具：

```kotlin
val bytes = ImageUtils.bitmap2Bytes(bitmap)
val round = ImageUtils.toRound(bitmap)
ImageUtils.save(bitmap, file, Bitmap.CompressFormat.PNG)
```

`ImageUtils` 适合 Bitmap 转换、裁剪、压缩、保存等底层处理；普通业务图片展示优先使用项目图片加载 skill（如 `onion-image-loader`），不要手动解码大图到内存。

## 时间、倒计时和线程

时间格式化：

```kotlin
val text = TimeUtils.millis2String(timeMillis, "yyyy-MM-dd HH:mm:ss")
val millis = TimeUtils.string2Millis(text, "yyyy-MM-dd")
```

`TimeUtils` 内部用 ThreadLocal 缓存 `SimpleDateFormat`，适合通用时间转换。业务模块已有专用 `DateUtil` 或展示规则时，优先沿用模块附近代码。

倒计时：

```kotlin
private val countDown = CountDownManager(60_000L, CountDownManager.ONE_SECOND) { remain ->
    renderRemain(remain)
}

countDown.star()
countDown.onDestroyed()
```

`CountDownManager` 基于 RxJava，页面销毁时必须调用 `onDestroyed()`，避免泄漏。

主线程调度：

```kotlin
ThreadUtils.runOnMainThread {
    renderUi()
}

ThreadUtils.runOnMainThreadDelayed({
    retry()
}, 300L)
```

新协程代码优先使用 `viewModelScope` / `lifecycleScope`；`ThreadUtils` 适合和 Java、回调式 SDK、历史代码衔接。

## Log 和异常兜底

日志：

```kotlin
LogUtils.d("load success", "PageTag")
LogUtils.longInfo("PageTag", longMessage)
```

`LogUtils.init(isEnable)` 控制是否输出日志。业务诊断、远端问题追踪、需要落盘或上报的日志不要只写 `LogUtils`，应使用 `onion-diagnosis-log`。

异常兜底：

```kotlin
catchException {
    optionalUiAdjustment()
}

val result = catchExceptionOrNull {
    parseOptionalConfig()
}
```

`catchException` 默认会吞异常。只能用于非关键 UI 兜底、可降级的兼容逻辑；不要包住支付、登录、数据提交、权限结果、网络请求主流程。关键异常至少走带 `catch` 回调的重载并记录诊断日志。

## TimeMonitor

启动耗时、Web 耗时等阶段性耗时统计可使用 `TimeMonitorManager`：

```kotlin
TimeMonitorManager.setPointListener { eventKey, category, values ->
    PointManager.postPoint(eventKey, category, values)
}

val monitor = TimeMonitorManager.getLaunchMonitor()
```

`TimeMonitorManager` 只负责耗时模型和埋点回调桥接；具体事件名、category、业务参数仍遵循 `onion-points`。

## 不适合放进 coreUtils skill 的内容

- Maven 凭据、私服账号密码、固定版本号。
- 系统设备标识、Activity 栈、网络状态监听：放到 `onion-system-utils`。
- HTTP 接口、Retrofit、缓存 Header：放到 `onion-network`。
- 运行时权限申请流程：放到 `onion-permissions`。
- 图片展示加载策略：放到 `onion-image-loader`。

## 检查清单

- 是否使用了正确包名：`platform.utils` 还是 `platform.system_utils`。
- 是否避免照抄旧文档中的过期初始化方式。
- 是否没有把 Maven 凭据或固定版本写入代码/skill。
- 是否优先使用强类型数据模型，避免无必要的 `Map<String, Any>` 扩散。
- 是否没有在主线程执行大文件 IO、图片解码/压缩、压缩包处理。
- 是否在页面销毁时释放 `CountDownManager`、监听器或延迟任务。
- 是否没有用 `catchException` 吞掉关键业务异常。
- 页面点击事件是否默认使用 `interceptClick`，没有新增普通 `setOnClickListener`。
