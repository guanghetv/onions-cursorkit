---
name: onion-points
description: >-
  洋葱 Android 项目埋点约定：PointManager.postPoint、模块 Tracer/Trace、eventKey/category
  与参数 map 写法。Use when adding, modifying, reviewing, or explaining tracking code that calls
  PointManager.postPoint, SceneTracer, or module tracer helpers.
---

# 洋葱埋点（PointManager.postPoint）用法

## 适用范围

使用 `com.yangcong345.platform.points.PointManager` 上报埋点。项目里常见形式：

```kotlin
PointManager.postPoint(eventKey, category)
PointManager.postPoint(eventKey, category, params)
```

`params` 常见为 `mapOf(...)`、`mutableMapOf(...)`、`HashMap<String, Any>()`；存量代码里也存在 `Any?`，新增代码优先用非空、明确类型的 `Map<String, Any>`。

## 新增埋点优先放哪里

优先复用当前业务模块已有的 `*Tracer.kt`、`*Trace.kt`、`*Tracker.kt`，例如：

- `SplashTracer`
- `UserCenterTracer`
- `HomeworkDetailTracer`
- `TaskListTrace`
- `LadderTrack`

如果当前模块没有 tracer，优先新建小的 `object XxxTracer`，页面/Adapter/Presenter 里只调用语义化方法，不要把大量 eventKey、category、参数拼装散落在 UI 代码里。

Java 存量文件可以直接调用 `PointManager.postPoint(...)`，但新增 Kotlin 业务代码优先走 tracer 封装。

如果同一业务同时提供 XML 和 Compose 两种 UI 示例，优先共用一个 tracer，通过 `page` 参数区分来源，不要复制两套埋点对象：

```kotlin
object PageTracer {
    private const val CATEGORY_SITE = "site"

    fun clickXmlButton(button: String) {
        clickButton(page = "xml", button = button)
    }

    fun clickComposeButton(button: String) {
        clickButton(page = "compose", button = button)
    }

    fun loadResult(page: String, success: Boolean, itemCount: Int, message: String = "") {
        PointManager.postPoint("get_PageResult", CATEGORY_SITE, mapOf("page" to page, "success" to success, "itemCount" to itemCount, "message" to message))
    }

    private fun clickButton(page: String, button: String) {
        PointManager.postPoint("click_Page_Button", CATEGORY_SITE, mapOf("page" to page, "button" to button))
    }
}
```

## eventKey 命名

eventKey 必须以产品/埋点文档为准；不要自行翻译或改大小写。项目已有常见前缀：

- `enter...`：进入页面或模块，例如 `enterHomeworkTopic`。
- `click...`：点击行为，例如 `clickHTAnswerButton`。
- `popup...` / `pop...`：弹窗曝光，例如 `popup_LoginSignPrivacyPage`。
- `get...`：曝光、拉取或展示类事件，例如 `get_OperateBanner`。
- `dev...`：开发诊断类事件，例如 `devGetPermission`。

同一 tracer 内多个地方复用的 eventKey，用 `private const val` 放在文件顶部；只出现一次且业务已有同类写法时，可以直接字符串，但不要为了“统一”大规模改动存量代码。

## category 选择

category 使用业务已有常量或当前文件局部常量，避免臆造新分类。项目常见分类：

- `PointMeta.CATEGORY_SITE` 或 `"site"`
- `PointMeta.CATEGORY_SETTING` 或 `"setting"`
- `PointMeta.CATEGORY_OPERATE` 或 `"operate"`
- `PointMeta.CATEGORY_LEARN` 或 `"learn"`
- `PointMeta.CATEGORY_HOMEWORK` 或 `"homework"`
- `PointMeta.CATEGORY_PAY` 或 `"pay"`
- `PointMeta.CATEGORY_TASK`
- `PointMeta.CATEGORY_SHOW`
- `LadderTrack.CATEGORY_ATHLETICS`

如果同文件已经定义了 `CATEGORY` / `CATE_GORY` / `CATEGORY_*`，优先沿用本文件写法；不要只为改名修正历史拼写。

## 参数 map 写法

参数 key 和 value 必须贴合埋点文档或同类事件。项目常见 key：

- 通用按钮：`button`
- 位置：`position`
- 运营资源：`operateId`
- 作业/任务：`homeworkId`、`taskId`
- 视频：`videoId`、`videoName`、`videoType`
- 弹窗/页面来源：`from`、`type`、`pageType`
- 状态：`status`、`option`
- 错误/诊断：`message`、`error`、`reason`、`duration`

简单固定参数优先：

```kotlin
PointManager.postPoint(EVENT_CLICK, CATEGORY_SITE, mapOf("button" to button))
```

需要条件计算或逐步填充时：

```kotlin
val values = HashMap<String, Any>()
values["homeworkId"] = homeworkId
values["button"] = if (isContinue) "continue" else "begin"
PointManager.postPoint(EVENT_CLICK_START, CATEGORY_HOMEWORK, values)
```

避免把实体对象、Context、View、Throwable 直接放进 params。异常和响应信息只传埋点文档需要的字符串、数字、布尔值或稳定 id。

## 公共参数不要手动补

埋点公共参数由 `PlatformPointTask` 通过 `PointManager.setParamsProvider` 统一注入，并根据隐私协议、游客、定制平板等状态处理。新增业务埋点不要手动添加用户、设备、VIP、安装时间、session 等公共字段。

隐私协议未同意时也由初始化逻辑切换到游客公共参数；业务埋点只负责业务字段。

## 付费/运营场景

部分付费和运营场景在 `PointManager.postPoint(...)` 之外还会调用 `SceneTracer.traceClickPay(...)` 或 `SceneTracer.traceShowPay(...)`。如果修改已有付费入口、运营 banner、开屏广告等代码，先查看同文件是否已有 `SceneTracer` 调用；新增同类埋点时保持双上报语义一致，不要只加其中一个。

## 调用时机

- 页面曝光/进入：通常在 `onResume()`、页面展示成功、弹窗实际展示后调用。
- 点击：在点击处理里、跳转或 dismiss 前后均有存量写法；新增时优先放在用户动作确认发生的位置。
- 网络/诊断：只上报明确成功、失败、超时、数据异常等状态，不要在重试链路中无区分重复上报。
- ViewModel 请求结果埋点放在 `runCatching` 的 `onSuccess` / `onFailure` 等结果确定后上报；不要在请求开始时提前上报成功/失败。

对于可能高频触发的点击、滚动、输入、生命周期回调，先确认是否已有节流或只需上报一次，避免重复埋点。

## 修改检查清单

新增或改动埋点前后检查：

- 是否已有相邻业务 tracer 可复用。
- eventKey、category、参数 key 是否与埋点文档或同类代码一致。
- 参数值是否完成业务语义转换，例如 `0/1/-99` 转为 `video/practice/TestPaper`。
- 是否误加公共参数或敏感信息。
- 是否在付费/运营场景遗漏对应 `SceneTracer`。
- 是否因生命周期或 Adapter 复用导致重复上报。
