---
name: yc-switch-controller
description: 当 Android 项目需要接入、使用或维护洋葱开关配置 SDK，涉及 coreSwitchController、switch_controller、com.yangcong.switch_controller、SwitchController、SwitchProvider、SwitchManager.createSwitch、SwitchV2、SwitchDataCallback、MoreConfig、BaseResBean、SwitchDetailType 或 ycswitchcontroller 源码时使用。
---

# YC Switch Controller

## 核心规则

把开关库当 SDK 使用，不要假设接入方项目已经初始化完成。先确认三件事：

1. Application 是否已调用 `SwitchController.init(...)`，并提供正确的 `api` 与 `SwitchProvider`。
2. 业务要读取的是哪个大配置 `topicKey`，以及该 `topicKey` 下的哪个子配置 `key`。
3. 是否需要自动刷新；同一个 `topicKey` 的 `isRefresh` / `refreshTime` 以第一次 `createSwitch(...)` 为准。

源码参考仓库：`ycswitchcontroller`（按本机实际路径定位）。

## 接入步骤

1. 添加依赖：常见 alias 是 `coreSwitchController`，Maven coordinate 为 `com.yangcong345.platform:switch_controller:<version>`。
2. 初始化宿主基础能力：`ContextProvider`、`ServiceFactory.setBaseUrl(...)`、`OnionNetwork` 拦截器和缓存能力。
3. 在 Application 阶段调用 `SwitchController.init(isDebug, api, refreshTime, switchProvider)`。
4. `SwitchProvider` 必须提供 `getUserId()`、`getOmvd()`、`getAppVersionCode()`；`MoreConfig` 黑白名单依赖这些值。
5. 使用 `SwitchManager.createSwitch(topicKey, isRefresh, refreshTime)` 获取 `SwitchV2`，再通过 `registerSingle`、`registerSticky` 或 `requestSingle` 读取子配置。

## 使用部分

- 单次读取：`SwitchManager.createSwitch(SwitchManager.SWITCH_ANDROID).registerSingle(key, callback)`。
- 持续监听：`registerSticky(key, callback)`，会多次回调，离开业务生命周期时调用 `unRegister(key)`。
- 自动刷新：第一次 `createSwitch(topicKey, true, refreshTime)` 时开启，首次刷新延迟约 60 秒，之后按 `refreshTime` 间隔刷新。
- 同一个 `topicKey` 重复 `createSwitch(...)` 会返回同一个 `SwitchV2`；后续参数不会生效。
- 回调通过 `SwitchDataCallback<T>` 解析 JSON；`onResult` / `onFail` 在主线程分发。

## MoreConfig 使用

- 配置模型需要继承 `BaseResBean(moreConfig)` 或至少保留 `moreConfig: MoreConfig?` 字段。
- SDK 不会自动改业务开关值；业务在 `onResult` 中调用 `SwitchManager.changeResFromDetail(bean.moreConfig)`，再根据 `BLACK`、`WHITE`、`DEFAULT` 自行覆盖默认策略。
- `BLACK` 优先于 `WHITE`；都未命中返回 `DEFAULT`。
- `MoreConfig` 命中依赖 `SwitchProvider` 的 `userId`、`omvd`、`appVersionCode`，以及设备 `Build.BRAND`、`Build.MODEL`、`Build.VERSION.SDK_INT`。
- 多个 `SwitchDetail` 的实现语义不是理想化的简单 OR；配置多人/多机时优先放在同一条 `SwitchDetail` 的列表字段里。

## 必须保持的约束

- `SwitchController.init(...)` 只生效一次，重复调用会直接返回。
- `SwitchController.mApi` 为空时不会请求，也不会回调错误。
- 缺失子配置 key 时只在 debug 下 toast，通常不会走 `onFail`。
- `registerSingle` 成功或失败分发后会自动移除；`registerSticky` 不会自动移除。
- `requestSingle` 是 `suspend inline`，但内部使用 `runBlocking(Dispatchers.IO)`；不要在敏感线程随意调用。
- 新代码不要使用已废弃的 `SwitchDataController`，统一使用 `SwitchManager`。

详细 API、`MoreConfig` 字段、缓存语义和源码入口见 [reference.md](reference.md)。

## 常见错误

- 先用 `createSwitch(topicKey, false)`，后面再用 `createSwitch(topicKey, true)` 期望开启轮询。
- 忘记初始化 `SwitchProvider`，导致黑白名单命中异常。
- 以为 `MoreConfig` 会自动改 `open`、`enable` 等业务字段。
- 把版本名字符串用于 `appVersion.equal`，实际匹配的是 `versionCode: Int`。
- 使用 `registerSticky` 后不 `unRegister`，导致重复回调或泄漏。
- 直接相信 README 旧版本示例，未核对源码签名和当前发布版本。
