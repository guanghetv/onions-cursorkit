---
name: yc-webview-android
description: 当 Android 项目需要接入、使用或维护洋葱浏览器 SDK，涉及 ycwebview、ycwebpage、webcontainer、webPage、bridge-core、bridge-function、riki-core、riki-function、riki-annotation、riki-compiler、riki-plugin、riki-plugin-ksp、webFunctionCallBack、thired-core、YCWebHelper、YCWebPageView、YCWebView、Module.setup、RikiAutoRegister、BridgeTransfer 或 ycwebview 源码时使用。
---

# YC WebView Android

## 核心规则

把洋葱浏览器当 SDK 使用，不要假设接入方项目已有 WebView、桥接或 Riki 环境。先确认三件事：

1. 接入方只需要 WebView 容器，还是还需要页面容器、旧桥、Riki、三方桥和预制业务 bridge function。
2. Application 是否完成 `YCWebHelper.onCreate()`、`Module.setup(...)`、桥挂载、`WebCallBackHelper` 等初始化。
3. 页面是通过 `YCWebHelper.openUrl(...)` 打开，还是直接嵌入 `YCWebPageView` / `YCWebViewFragment` / `YCWebView`。

源码参考仓库：`ycwebview`（按本机实际路径定位）。

## 依赖选择

- WebView 核心容器：`com.yangcong345.android:ycwebview`（源码模块 `webcontainer`）。
- 页面容器与打开页面：`com.yangcong345.android:ycwebpage`（源码模块 `webPage`）。
- 旧版 JS bridge：`com.yangcong345.android:bridge-core`，预制旧桥能力用 `bridge-function`。
- Riki 运行时：`riki-core`，按需接入预制能力 `riki-function`。
- 自定义 Riki module：再接入 `riki-annotation`、`riki-compiler`，并配置 `riki-plugin`/Booster 自动注册链路。
- 三方桥：`com.yangcong345.android:thired-core`，拼写固定为 `thired`，不要改成 `third`。
- 宿主业务回调：`com.yangcong345.android:webFunctionCallBack`，artifact 名保留驼峰。

## 接入步骤

1. 添加所需 Maven artifact，并对齐洋葱私服、版本 catalog、Kotlin kapt/KSP 配置。
2. 初始化宿主基础能力：`ContextProvider`、`Preferences`、网络、权限、下载、分享、路由、开关等按接入方已有基础库处理。
3. 配置 WebView 内核：按业务需要调用 `YCWebHelper.specifyWebCore(...)`，X5 场景先处理隐私同意和下载策略。
4. 调用 `YCWebHelper.onCreate()`，让 `YCWebViewCoreManager` 配置多进程 WebView 路径和内核。
5. 调用 `YCWebHelper.setBridgeMounterLister(...)` 挂载需要的 `TraditionMountHelper`、`RikiMountHelper`、`ThirdMountHelper`。
6. 调用 `Module.setup(Module.Contract)`，提供 header、URL 公参、监控、页面生命周期、错误页等宿主能力。
7. 需要预制能力时，注册 `WebComFunction`、`RikiBridgeCompact`、`WebCallBackHelper`、`ThirdBridgeHelper`。
8. 打开页面优先使用 `YCWebHelper.openUrl(context, url, extraMap)`；嵌入式场景再直接使用 `YCWebPageView` 或 `YCWebViewFragment`。

## 必须保持的约束

- `Module.setup(...)` 只能调用一次；未 setup 或重复 setup 都会抛异常。
- `RikiAutoRegister.createRikiMap()` 源码为空是预期，真实映射依赖 `riki-plugin`/Booster 在编译期注入，不要手改。
- 自定义 `@RikiNativeModule` 时，常规链路使用 `kapt(libs.rikiCompiler)`；若改用 KSP，先确认 `riki-plugin-ksp` 发布名和工程配置。
- `YCWebHelper.openUrl(...)` 会处理 `YCWebConfig`、orientation、extras、Activity flags 和路由，不要随意绕过。
- `extraMap` / `contextMap` 会通过 Intent 传递，值必须可序列化。
- 桥挂载顺序和子集按业务选择，但旧桥转 Riki 需要 `BridgeTransfer`、`RikiBridgeCompact`、`RikiAutoRegister` 协同。

## 使用部分

- 打开普通 H5：使用 `YCWebHelper.openUrl(context, url, extraMap)`。
- 配置页面展示：通过 URL query 或 `YCWebConfig` 控制横竖屏、标题栏、失败页、loading、尺寸比例、返回拦截等。
- 嵌入页面：使用 `YCWebPageView` 或 `YCWebViewFragment`，并按宿主生命周期处理显示、隐藏、暂停、恢复。
- 文件选择、图片上传、权限、WebChromeClient 能力优先复用 `webPage` 已有封装。
- 业务 native 能力优先通过 `WebFunctionCallBack`、旧桥 module 或 Riki module 扩展，不要在容器层硬编码业务。

## 源码维护规则

- `webcontainer` 是内核与 `YCWebView` 抽象层，`webPage` 是页面容器层，bridge/Riki/thired 是增强能力层；改动前先判断归属层。
- 修改 `YCWebViewCoreManager`、X5 选择、隐私门禁、多进程路径时，按 SDK 级兼容性处理。
- 修改 Riki 注解、compiler、plugin、`RikiAutoRegister`、`RikiBridgeCompact` 时，同时验证编译期生成和运行时 bridge map。
- 修改 URL 拦截、白名单、错误页、监控、文件选择时，覆盖普通打开、嵌入打开、返回键、权限和生命周期场景。
- 不复述或提交仓库中的 Maven 账号口令等敏感信息。

详细 artifact、初始化样板、桥接链路和源码入口见 [reference.md](reference.md)。

## 常见错误

- 只接 `ycwebview`，漏掉 `ycwebpage`、bridge、Riki 或 callback，导致页面能开但 JS/native 能力失效。
- 把 `thired-core` 改成 `third-core`。
- 看到 `RikiAutoRegister.createRikiMap()` 为空就手动注册，忽略编译期注入。
- 忘记 `Module.setup(...)` 或重复 setup。
- 没挂 `WebCallBackHelper`，导致 riki-function 里的小程序、分享、客服、路由等能力无宿主实现。
- 绕过 `YCWebHelper.openUrl(...)`，丢失 `YCWebConfig`、路由和 query 解析。
