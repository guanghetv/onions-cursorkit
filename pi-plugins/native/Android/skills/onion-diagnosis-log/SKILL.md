---
name: onion-diagnosis-log
description: >-
  洋葱 Android 项目诊断日志约定：DiagnosisLog.log、TraceLog、SendType.LOCAL/REMOTE、
  category/event/content 写法。Use when adding, modifying, reviewing, or explaining diagnostic
  logs for startup, network, DNS, printer, crash, jump, video, popup, or other troubleshooting code.
---

# 洋葱诊断日志（DiagnosisLog.log）用法

## 适用范围

使用 `com.yangcong345.diagnosis.log.DiagnosisLog` 记录可排查问题的诊断日志。常见调用：

```kotlin
DiagnosisLog.log(category, event, content)
DiagnosisLog.log(category, event, content, SendType.REMOTE)
DiagnosisLog.log(category, event, content, SendType.LOCAL)
DiagnosisLog.log(category, event, content, sendType = SendType.LOCAL)
```

`content` 在项目中常见为 `String`、`Map<String, Any?>`、`mapOf(...)`、`Gson().toJson(map)` 或 `data.toString()`。

## 与业务埋点的区别

`DiagnosisLog.log` 是诊断日志，不是用户行为埋点。不要用它替代 `PointManager.postPoint(...)`：

- 用户曝光、点击、转化统计：用 `PointManager.postPoint(...)`。
- 技术链路、异常、超时、配置、状态机、设备环境排查：用 `DiagnosisLog.log(...)`。
- 付费/运营场景若已有 `PointManager` / `SceneTracer`，诊断日志只补充技术排查信息，不承载业务统计口径。

## 参数语义

`category` 表示诊断日志所属模块，优先复用当前文件或模块已有常量。项目常见值：

- `LaunchAd`：开屏广告链路，见 `SplashADService.CATE_GORY`。
- `AdAlert`：首页运营弹窗链路，见 `MainPopupDataProvider.CATE_GORY`。
- `printer`：打印链路，见 `PrinterManager.PRINTER_CATEGORY`。
- `download`：下载/PDF 等下载链路。
- `dev` / `dev_player`：开发诊断或播放器诊断。
- `releaseCrash`：线上异常排查。
- `BusinessVideo`：业务视频链路。
- `Arouter`：页面跳转/拦截链路。
- `DNS_CATEGORY`：DNS 链路。

`event` 是当前步骤或异常点，优先使用稳定英文标识，例如：

- 启动/请求：`preloadLaunchAdStart`、`loadLaunchAdSuccess`、`loadLaunchAdFail`、`loadLaunchAdTimeout`。
- 弹窗：`checkToShow`、`postToShowPopupDialog`、`showPopupDialog`、`showPopupDialogError`。
- 打印：`checkConnectState`、`notFoundBluetoothAdapter`、`searchDiscovery`、`printImgError`。
- 诊断异常：`QRCodeScanActivityOnQRCodeRead`、`YCAPPSignError`、`canHandleError`。

不要把中文句子当作 `event`；中文说明放在 `content`。

## SendType 选择

默认不传 `SendType` 时按诊断库默认行为处理，适合普通链路流水和本地排查信息。

使用 `SendType.LOCAL`：

- 日志体较大，主要供本地链路串联，例如成功响应 body。
- 高频但仍有排查价值的状态，例如 DNS 某些失败分支。
- 超时、成功等不一定需要即时远端关注的事件。

使用 `SendType.REMOTE`：

- 线上需要主动回收的异常、失败、超时、黑白名单判断、签名异常、跳转不支持、证书/DNS 关键问题。
- 用户反馈后需要远端定位的关键链路节点。
- 低频且有明确排查价值的启动、网络、打印、下载、播放器异常。

不要把高频循环、列表遍历、输入变化、滚动回调无条件打成 `SendType.REMOTE`。

## content 写法

简单状态可以用字符串：

```kotlin
DiagnosisLog.log(CATEGORY, "loadLaunchAdFail", "exception: ${e.message}", SendType.REMOTE)
```

多个结构化字段优先用 `mapOf`：

```kotlin
DiagnosisLog.log(
    PrinterManager.PRINTER_CATEGORY,
    "searchEnd",
    mapOf("isSearchBlueSuccess" to isSuccess, "searchTime" to cost)
)
```

已有链路要求字符串时，可使用 `map.toString()` 或 `Gson().toJson(map)`，但新增代码优先保持结构化 `Map`，除非同模块已有后端消费约定。

异常日志不要只写 `"error"`，至少包含当前动作、关键 id、错误信息：

```kotlin
DiagnosisLog.log(
    "download",
    "pdfOnline",
    mapOf("pdfUrl" to pdfUrl, "error" to e?.message),
    SendType.REMOTE
)
```

## 敏感信息与日志体大小

诊断日志可能远端上报，新增日志时避免直接输出：

- token、cookie、authorization、手机号、身份证、完整用户资料。
- 完整请求头、完整 HTML、大文件内容、图片/base64。
- 过大的 response body 或列表对象。

确实需要定位时，只上报稳定 id、状态码、错误码、耗时、数量、开关状态、资源位 id、业务 id。长对象优先摘要化，例如 `size`、`id`、`code`、`message`。

## 调用时机

- 网络请求：记录 start、success、fail、timeout 中有排查价值的节点。
- 配置/开关：记录配置生效、切换、异常解析，避免每次访问都重复打远端日志。
- 权限/设备：记录缺失权限、蓝牙/打印状态、设备黑白名单等低频状态。
- 异常 catch：记录异常信息后继续原有错误处理，不要因为日志再次抛异常。
- 回调/释放：只在确实需要排查生命周期或泄漏时记录。

高频回调需加条件、采样或一次性标记。项目里已有 `isSend`、网络状态判断、开关判断等模式，新增远端日志应遵守同类限制。

## TraceLog

跨多个步骤的链路诊断可使用 `TraceLog(category, event)`：

```kotlin
val traceLog = TraceLog(CATEGORY, "loadLaunchAdStart")
traceLog.add("welcomeInfo: ${welcomeInfo?.toString()}")
// ...
traceLog.end(SendType.REMOTE)
```

适合启动、广告加载、长链路请求等需要串联多个阶段的场景。简单单点状态使用 `DiagnosisLog.log(...)` 即可。

## 修改检查清单

新增或修改诊断日志前后检查：

- 是否应使用诊断日志，而不是业务埋点。
- `category` 是否复用模块已有常量。
- `event` 是否稳定、英文、可检索。
- `content` 是否包含定位必需字段，且没有敏感信息或过大内容。
- `SendType.REMOTE` 是否低频且有远端排查价值。
- 是否处于循环、生命周期、高频回调中；如是，是否有限流、条件或开关。
- catch 中记录日志是否不会吞掉原有错误处理或改变业务行为。
