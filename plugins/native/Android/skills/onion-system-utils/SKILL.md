---
name: onion-system-utils
description: >-
  洋葱 Android coreSystemUtils / ycsystemutil / system-utils 使用约定。Use when working
  with com.yangcong345.platform.system_utils, ActivityStack, AppConstantInfo,
  BuildType, NetEnvironment, DeviceUtil, DeviceInfoHelper, ClipboardUtil,
  NetworkUtils, NetStateUtil, AppUtils, KeyboardUtils, ResourceUtil, RomUtil,
  PackageUtil, ShareFileUtils, or Android system utility code.
---

# 洋葱系统工具库（coreSystemUtils / system-utils）

## 适用范围

使用 `com.yangcong345.platform.system_utils` 包下工具类时应用本 skill。它覆盖系统能力和设备能力，不覆盖业务网络接口封装；Retrofit、`ServiceFactory`、`OnionNetwork`、HTTP Header 缓存策略请使用 `onion-network`。

常见 import：

```kotlin
import com.yangcong345.platform.system_utils.ActivityStack
import com.yangcong345.platform.system_utils.AppConstantInfo
import com.yangcong345.platform.system_utils.BuildType
import com.yangcong345.platform.system_utils.NetEnvironment
import com.yangcong345.platform.system_utils.DeviceUtil
import com.yangcong345.platform.system_utils.DeviceInfoHelper
import com.yangcong345.platform.system_utils.ClipboardUtil
import com.yangcong345.platform.system_utils.NetStateUtil
import com.yangcong345.platform.system_utils.NetworkUtils
```

注意 `NetworkUtils` 有两个不同包名：

- `com.yangcong345.platform.system_utils.NetworkUtils`：系统网络状态、网络类型、WiFi、IP、网络监听。
- `com.yangcong345.platform.net.NetworkUtils`：业务网络 Header 常量，如 `KEY_IGNORE_TOKEN`、`KEY_IGNORE_TOAST`。

不要混用这两个类；写代码时优先显式 import 或使用全限定名。

## 初始化约定

应用启动时必须先初始化全局 Context：

```kotlin
ContextProvider.setApplication(this)
```

项目中通常随后初始化系统常量和 Activity 栈：

```kotlin
AppConstantInfo.init(
    BuildConfig.BUILD_TYPE.lowercase() != BuildType.RELEASE.value.lowercase(),
    BuildType.fromValue(BuildConfig.BUILD_TYPE) ?: BuildType.RELEASE
)

ActivityStack.register(this)
```

`ActivityStack.register(application)` 只应在 `Application` 初始化阶段注册一次；如果没有注册，`getTopActivity()`、前后台监听、Activity 栈相关能力不可靠。

不要在 skill 或示例中写 Maven 仓库账号、密码或固定版本号。依赖版本和仓库配置以当前项目已有 Gradle 配置为准。

## 隐私授权

涉及设备标识、剪贴板、三方 SDK 安全信息时，先确认用户已同意隐私协议。当前项目会在统一入口设置：

```kotlin
DeviceUtil.setAgreePrivacy(agree)
ClipboardUtil.setAgreePrivacy(agree)
```

设备标识相关调用需尊重这些开关：

- `DeviceUtil.getAndroidID()`：未授权时返回空字符串；授权后读取并缓存。
- `DeviceUtil.getMacAddress()`：未授权时返回空字符串，并需要相应网络权限。
- `DeviceInfoHelper.getYCBase64DeviceId()`：未授权时返回安全占位前缀，不应当当作真实设备 ID。
- `ClipboardUtil.copyText()` / `getText()` / `copyUri()` / `getUri()`：未授权时不读写剪贴板。

新增代码不要绕过这些工具直接读取 Android ID、MAC、IMEI、剪贴板等敏感信息。确有需要时，先走权限申请 skill 和隐私授权流程。

## AppConstantInfo

`AppConstantInfo` 保存当前包的 debug 状态、构建类型和网络环境。

```kotlin
if (AppConstantInfo.isDebug()) {
    // debug-only logic
}

when (AppConstantInfo.getNetEnvironment()) {
    NetEnvironment.LOCAL -> useLocal()
    NetEnvironment.STAGING -> useStaging()
    NetEnvironment.RELEASE -> useRelease()
}
```

构建类型映射：

- `DEBUG` / `IN_TEST` -> `NetEnvironment.LOCAL`
- `STAGING` / `MONKEY` -> `NetEnvironment.STAGING`
- `ONLINE_TEST` / `RELEASE` -> `NetEnvironment.RELEASE`

如果后门或调试面板允许切换环境，使用：

```kotlin
AppConstantInfo.setNetEnvironment(NetEnvironment.STAGING)
```

不要在业务代码里散落 `BuildConfig.BUILD_TYPE == "..."` 判断；优先使用 `AppConstantInfo` 和 `BuildType.fromValue()`。

## ActivityStack

用于 Activity 栈、前后台状态和从 Context 兜底获取 Activity。

```kotlin
val activity = ActivityStack.getActivityByContext(context)
    ?: ActivityStack.getTopActivity()

if (ActivityStack.isActivityAlive(activity)) {
    // use activity
}
```

前后台监听：

```kotlin
private val appStatusListener = object : OnAppStatusChangedListener {
    override fun onForeground(activity: Activity?) {
        // app foreground
    }

    override fun onBackground(activity: Activity?) {
        // app background
    }
}

ActivityStack.addOnAppStatusChangedListener(appStatusListener)
ActivityStack.removeOnAppStatusChangedListener(appStatusListener)
```

约定：

- 监听器必须在不需要时移除，避免持有页面对象。
- `getTopActivity()` 只做兜底；页面内优先使用当前 `Activity` / `Fragment.requireActivity()`。
- 关闭页面优先调用页面自身 `finish()`；批量退出、清栈、前后台判断再使用 `ActivityStack`。

## 网络状态工具

只判断系统网络状态时使用 `system_utils`：

```kotlin
val connected = NetStateUtil.isConnected()
val netType = NetStateUtil.getNetType()
val networkType = NetworkUtils.getNetworkType()
```

选择建议：

- 简单判断是否联网：`NetStateUtil.isConnected()` 或 `NetworkUtils.isConnected()`。
- 需要 WiFi / 2G / 3G / 4G / 5G / 以太网枚举：`NetworkUtils.getNetworkType()`。
- 需要字符串型网络分类、业务已有代码已使用 `NetStateUtil.NetType`：沿用 `NetStateUtil`。
- 需要网络变化监听：`NetworkUtils.registerNetworkStatusChangedListener(listener)`，并在生命周期结束时注销。

示例：

```kotlin
private val listener = object : NetworkUtils.OnNetworkStatusChangedListener {
    override fun onDisconnected() {
        renderNoNetwork()
    }

    override fun onConnected(networkType: NetworkUtils.NetworkType) {
        reloadIfNeeded(networkType)
    }
}

NetworkUtils.registerNetworkStatusChangedListener(listener)
NetworkUtils.unregisterNetworkStatusChangedListener(listener)
```

注意：

- `NetworkUtils.isAvailable()` / `isAvailableByDns()` 会做 DNS 检测，不适合在主线程、频繁 UI 渲染或高频轮询里调用。
- 网络状态工具需要 Manifest 权限，如 `ACCESS_NETWORK_STATE`、`INTERNET`、`ACCESS_WIFI_STATE`；运行时权限按 Android 版本和业务需要处理。

## 设备和 ROM 信息

常用设备信息：

```kotlin
val manufacturer = DeviceUtil.getManufacturer()
val model = DeviceUtil.getModel()
val sdk = DeviceUtil.getSDKVersionCode()
val isTablet = DeviceUtil.isTablet()
val isRooted = DeviceUtil.isDeviceRooted()
```

风险设备检测：

```kotlin
val dangerResult = DeviceUtil.isDangerDevice()
if (dangerResult.isSuccess) {
    val reason = dangerResult.getOrNull()
}
```

ROM 判断使用 `RomUtil`：

```kotlin
if (RomUtil.isVivo()) {
    // vivo-specific workaround
}
```

约定：

- 设备厂商差异适配必须有明确原因，如状态栏、权限弹窗、后台限制、系统 WebView 等。
- 不要把厂商判断当成通用逻辑分支；能用标准 Android API 时优先标准 API。
- 获取 Android ID、MAC、IMEI、MEID、Serial 等标识前，先确认隐私授权、权限和 Android 版本限制。

## App、包和跳转

`AppUtils` 用于应用级操作：

```kotlin
val installed = AppUtils.isAppInstalled("com.tencent.mm")
val versionName = AppUtils.getAppVersionName()
val foreground = AppUtils.isAppForeground()
AppUtils.relaunchApp()
```

`PackageUtil` 用于包检测和签名校验：

```kotlin
val hasWeChat = PackageUtil.isInstall(context, PackageUtil.PACKAGE_NAME_WX)
val validYcSignature = PackageUtil.verifyYCSN(context)
```

谨慎使用：

- `AppUtils.relaunchApp()` 会重启应用并杀进程，只能用于明确的升级、热修、环境切换等场景。
- `AppUtils.exitApp()` / `ActivityStack.finishAllActivities()` 会影响全局页面栈，不要在普通返回场景使用。

## 键盘和剪贴板

键盘：

```kotlin
KeyboardUtils.showSoftInput(editText)
KeyboardUtils.hideSoftInput(activity)
val visible = KeyboardUtils.isSoftInputVisible(activity)
```

如果注册软键盘变化监听，必须按页面生命周期注销；修复软键盘泄漏或 Android 5497 问题时，先参考当前页面附近已有用法。

剪贴板：

```kotlin
ClipboardUtil.copyText(text)
val text = ClipboardUtil.getText()
```

剪贴板读写受 `ClipboardUtil.setAgreePrivacy(agree)` 控制。新增复制能力时，复制成功 Toast、埋点和异常兜底按当前模块已有交互处理。

## 资源和文件分享

资源查找和 assets/raw 读取：

```kotlin
val id = ResourceUtil.getDrawableIdByName("ic_example")
val text = ResourceUtil.readAssets2String("config/example.json")
```

动态资源名查找只在配置化、插件化、H5 协议等场景使用；普通 Android 资源优先直接使用 `R.drawable.xxx`、`R.string.xxx`。

系统分享文件：

```kotlin
ShareFileUtils.shareFile(context, path, "${context.packageName}.fileprovider")
ShareFileUtils.shareFileToWeChat(context, path, "${context.packageName}.fileprovider")
```

分享文件前确认：

- 文件真实存在且路径可访问。
- Android N+ 使用正确的 `FileProvider` authority。
- 已处理目标 App 未安装时的提示。

## 与其他 skill 的边界

- 运行时权限申请：使用 `onion-permissions`，不要在本 skill 里发明权限流程。
- Retrofit、接口缓存、请求 Header：使用 `onion-network`。
- 埋点：使用 `onion-points`。
- 诊断日志：使用 `onion-diagnosis-log`。
- 页面、Dialog、屏幕适配：使用 `onion-scaffold-pages` 或 `onion-compose-scaffold`。

## 检查清单

- 是否使用了正确包名，尤其是两个 `NetworkUtils`。
- 是否已在 Application 初始化 `ContextProvider`、`AppConstantInfo`、必要的 `ActivityStack.register()`。
- 是否尊重隐私授权开关，不直接读取敏感设备标识或剪贴板。
- 是否已申请或声明系统能力所需权限。
- 监听器是否在生命周期结束时注销。
- 是否避免在主线程做 DNS、网络可用性探测、文件 IO 等耗时操作。
- 是否避免将 Maven 凭据、内网地址、固定依赖版本写入代码或 skill。
