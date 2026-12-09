# YC WebView Android SDK 参考

## Artifact 与源码模块

源码参考仓库：`ycwebview`（按本机实际路径定位）。当前源码版本来自根 `gradle.properties` / version catalog：`VERSION=2.4.1`、`web_version = "2.4.1"`。

对外 artifact：

- `webcontainer` -> `com.yangcong345.android:ycwebview`，源码目录 `webcontainer/`。
- `webPage` -> `com.yangcong345.android:ycwebpage`，源码目录 `webPage/`。
- `bridgeCore` -> `com.yangcong345.android:bridge-core`，源码目录 `bridge-core/`。
- `bridgeFunction` -> `com.yangcong345.android:bridge-function`，源码目录 `bridge-function/`。
- `rikiCore` -> `com.yangcong345.android:riki-core`，源码目录 `riki-core/`。
- `rikiFunction` -> `com.yangcong345.android:riki-function`，源码目录 `riki-function/`。
- `rikiAnnotation` -> `com.yangcong345.android:riki-annotation`，源码目录 `riki-annotation/`。
- `rikiCompiler` -> `com.yangcong345.android:riki-compiler`，源码目录 `riki-compiler/`。
- `rikiCompilerKsp` -> `com.yangcong345.android:riki-plugin-ksp`，源码目录 `riki-compiler-ksp/`。
- `webFunctionCallBack` -> `com.yangcong345.android:webFunctionCallBack`，源码目录 `webFunctionCallBack/`。
- `thiredCore` -> `com.yangcong345.android:thired-core`，源码目录 `thired-core/`，拼写固定为 `thired`。
- `riki-plugin` -> `com.yangcong345.android:riki-plugin`，源码目录 `riki-gradle-plugin/`；这是 Gradle plugin classpath，不是普通运行时依赖，版本不一定等于 `web_version`。

## 各库职责

- `ycwebview`：WebView 内核选择、X5/System WebView、`YCWebViewCoreManager`、`YCWebView`、`YCWebWrapper`、`WebCoreEnum`、`X5CoreManager`。
- `ycwebpage`：页面容器、`WebVerticalActivity` / `WebHorizontalActivity` / `WebAutoActivity`、`YCWebViewFragment`、`YCWebPageView`、`YCWebHelper`、`YCRouterManager`、URL 拦截、白名单、文件选择、监控。
- `bridge-core`：旧版 JS bridge，`JsBridgeFactory`、`JsBridgeImpl`、`OmJsBridgeProtocol`、`TraditionMountHelper`、`BridgeTransfer`。
- `bridge-function`：预制旧桥业务模块，入口 `WebComFunction.register(...)`。
- `riki-core`：Riki 协议核心，`RikiCore`、`RikiWrapperHelper`、`JavaScriptRegister`、`NativeModule`、`Promise`、`RikiBridgeCompact`、`RikiMountHelper`。
- `riki-function`：预制 Riki native/js module，含 `RikiFunctionManager`。
- `riki-annotation`：`@RikiNativeModule` 与生成常量。
- `riki-compiler`：kapt 注解处理器，生成 `Riki$$<moduleName>` 类。
- `riki-plugin`：Booster ASM transform，改写 `RikiAutoRegister.createRikiMap()`。
- `webFunctionCallBack`：宿主实现打开小程序、订阅消息、客服、分享、路由等业务回调。
- `thired-core`：三方独立桥，`ThirdMountHelper`、`ThirdBridgeHelper`、`ThirdBridgeImpl`。

## 基础接入流程

基础 WebView + 页面容器依赖：

```kotlin
dependencies {
    implementation("com.yangcong345.android:ycwebview:<version>")
    implementation("com.yangcong345.android:ycwebpage:<version>")
}
```

需要 JS bridge / Riki / 三方桥等增强能力时，再按需添加：

```kotlin
dependencies {
    implementation("com.yangcong345.android:bridge-core:<version>")
    implementation("com.yangcong345.android:bridge-function:<version>")

    implementation("com.yangcong345.android:riki-core:<version>")
    implementation("com.yangcong345.android:riki-function:<version>")

    implementation("com.yangcong345.android:webFunctionCallBack:<version>")
    implementation("com.yangcong345.android:thired-core:<version>")
}
```

自定义 Riki module 时再添加注解和编译器：

```kotlin
dependencies {
    implementation("com.yangcong345.android:riki-annotation:<version>")
    kapt("com.yangcong345.android:riki-compiler:<version>")
}
```

同时需要在构建脚本配置 `riki-plugin` classpath 和 `com.didiglobal.booster` plugin，使 `RikiAutoRegister.createRikiMap()` 在编译期被注入。KSP artifact 发布名是 `riki-plugin-ksp`，不是 `riki-compiler-ksp`。

Application 初始化建议顺序：

```kotlin
ContextProvider.setApplication(application)

YCWebHelper.specifyWebCore(WebCoreEnum.X5_CORE) // 可选：不指定时走 SDK 内部策略
X5CoreManager.setAgreePrivacy(true)
YCWebHelper.onCreate()

YCWebHelper.setBridgeMounterLister(
    listOf(
        TraditionMountHelper::class.java,
        RikiMountHelper::class.java,
        ThirdMountHelper::class.java,
    )
)

Module.setup(object : Module.Contract {
    // 按宿主工程实现 header、URL 公参、监控、生命周期、错误页等能力
})
```

按需继续初始化：

- 旧桥预制能力：`WebBridgeCompact.addWebBridgeListener { WebComFunction.register(...) }`。
- Riki 自动注册：在 `RikiBridgeCompact.addRikiCoreListener` 的 `onRikiCoreReady` 中调用 `RikiBridgeCompact.addBridgeMap(RikiAutoRegister.createRikiMap())`。
- 旧桥转 Riki：用 `BridgeTransfer.setBridgeTransfer(webPage.hashCode(), ...)`。
- 宿主业务回调：`WebCallBackHelper.setWebFunctionCallBack(...)`。
- 三方桥：`ThirdBridgeHelper.setOnThirdBridgeMountListener(...)`。
- 隐私门禁：`WebViewClient.onCreate(object : WebViewClientInterface { ... })`。

## 打开和嵌入页面

普通打开：

```kotlin
YCWebHelper.openUrl(context, url, HashMap())
```

带配置打开：

```kotlin
val config = YCWebConfig(
    orientation = YCWebConfig.VERTICAL,
    showTitle = true,
    pageName = "页面标题",
    showFailPage = true,
    showLoading = true,
    interceptBack = false,
)
YCWebHelper.openUrl(context, url, config, contextMap)
```

`YCWebHelper.openUrl(...)` 内部会走 `YCRouterManager`，根据 `YCWebConfig` 打开 `WebVerticalActivity`、`WebHorizontalActivity` 或 `WebAutoActivity`。URL query / `YCWebConfig` 可控制 `horizontal`、`showTitle`、`pageName`、`showFailPage`、`showLoading`、`dimensionRatio`、`interceptBack` 等行为。

嵌入式页面：

- 使用 `YCWebPageView` 可直接拿到 `YCWebPageInterface`。
- 使用 `YCWebViewFragment` 可复用 SDK 页面生命周期。
- 底层 `YCWebView` 由 `YCWebViewCoreManager.createWebView(...)` 创建 X5 或 System 实现。

`contextMap` / `extraMap` 会通过 Intent 传递，值必须可序列化。

## Bridge 与 Riki

旧桥链路：

- `TraditionMountHelper` 挂载旧桥。
- `WebBridgeCompact.addWebBridgeListener(...)` 注册公共旧桥模块。
- `WebComFunction.register(webPage, webView, contextMap)` 注册预制能力。
- `BridgeTransfer` 可把旧桥方法转发到 Riki。

Riki 链路：

- 类上使用 `@RikiNativeModule(name = "...")` 或 `@BridgeJsModule`。
- 方法上使用 `@BridgeNativeMethod` 或 `@BridgeJsMethod`。
- `riki-compiler` 生成 `com.yangcong345.android.phone.riki.compiler.generated.Riki$$...`。
- `riki-plugin` 在编译期改写 `RikiAutoRegister.createRikiMap()`。
- 运行时通过 `RikiBridgeCompact.addBridgeMap(RikiAutoRegister.createRikiMap())` 注册映射。

不要把源码里的空 `RikiAutoRegister.createRikiMap()` 当作 bug。缺少 `riki-plugin`、Booster 或注解时，才会出现 map 为空、增强不可用或 transform 抛错。

## 生命周期、权限、拦截

- `BaseWebFragment` 协调 `onHiddenChanged`、`onResume`、`onPause` 与页面显示/隐藏。
- `YCWebPageInterface` 提供 `loadUrl`、`openImageChooserActivity`、`openFileChooser`、`addWebLifecycle`、`getYCWebViewInterface`。
- 文件选择使用 `FileChooser`，依赖图片选择和权限库。
- 白名单通过 `YCWebHelper.setInterceptListener(...)` 与 `WhiteListManager` 配置。
- 默认资源拦截链在 `WebInterceptorProcessor`，包含 `WhiteUrlInterceptor`、`FontWebInterceptor`，可选 `BigImgReportInterceptor`。
- X5 隐私、远程开关、Android 版本差异会影响内核选择和下载策略。

## 源码入口

- `webcontainer/src/main/java/com/yangcong345/webcontainer/webview/YCWebViewCoreManager.kt`
- `webcontainer/src/main/java/com/yangcong345/webcontainer/webview/YCWebView.kt`
- `webcontainer/src/main/java/com/yangcong345/webcontainer/webview/YCWebWrapper.kt`
- `webcontainer/src/main/java/com/yangcong345/webcontainer/webcore/x5/X5CoreManager.kt`
- `webPage/src/main/java/com/yangcong345/webpage/YCWebHelper.kt`
- `webPage/src/main/java/com/yangcong345/webpage/Module.java`
- `webPage/src/main/java/com/yangcong345/webpage/helper/YCRouterManager.kt`
- `webPage/src/main/java/com/yangcong345/webpage/view/YCWebPageView.kt`
- `webPage/src/main/java/com/yangcong345/webpage/container/YCWebViewFragment.kt`
- `bridge-core/src/main/java/com/yangcong345/tradition/mount/BridgeTransfer.kt`
- `bridge-function/src/main/java/com/yangcong345/bridge/module/WebComFunction.kt`
- `riki-core/src/main/java/com/yangcong345/android/phone/riki/wrapper/RikiAutoRegister.kt`
- `riki-core/src/main/java/com/yangcong345/android/phone/riki/wrapper/RikiBridgeCompact.kt`
- `riki-gradle-plugin/src/main/java/com/yangcong345/sdk/riki/register/RikiTransform.kt`
- `webFunctionCallBack/src/main/java/com/yangcong345/function/callback/WebFunctionCallBackHelper.kt`：类名是 `WebCallBackHelper`，接口是 `WebFunctionCallBack`
- `thired-core/src/main/java/com/yangcong345/foundation/thirdbridge/mount/ThirdMountHelper.kt`
- Demo：`app/src/main/java/com/yangcong345/ycwebview/DemoApplication.kt`、`DemoActivity.kt`

## SDK 维护检查清单

- 修改 `Module.Contract` 前，确认所有接入方都能实现新增方法。
- 修改 `YCWebHelper.openUrl(...)`、`YCRouterManager`、`YCWebConfig` 前，覆盖普通打开、Application context 打开、横竖屏、返回键和 extras。
- 修改 `RikiTransform`、注解、compiler、`RikiAutoRegister` 前，同时验证编译期生成和运行时 bridge map。
- 修改 `BridgeTransfer` 时确认页面销毁时有配对清理，避免按 `webPage.hashCode()` 注册后泄漏。
- 修改 X5、System WebView、隐私门禁、多进程路径时，覆盖 Android 版本差异。
- 修改文件选择、权限、上传下载、白名单、资源拦截时，覆盖 `WebViewClient` / `WebChromeClient` 相关行为。
- 仓库配置可能包含私服凭据等敏感信息，文档和提交中不要复述口令。
