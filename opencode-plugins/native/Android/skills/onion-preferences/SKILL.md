---
name: onion-preferences
description: >-
  Onion preferences (com.yangcong345.platform.preferences.Preferences): getGlobal vs getCurrent,
  IPreferences read/write. Use when adding or changing local prefs, user-scoped keys, cloud sync hooks,
  or PreferenceContextProvider setup. Not for business key naming conventions unless repo has patterns.
---

# 洋葱偏好库（Preferences）用法

依赖：`com.yangcong345.platform.preferences.Preferences`（及 `IPreferences` 接口能力）。

## 使用前：必须先初始化

应用启动时需调用 **`Preferences.setPreferenceContextProvider(PreferenceContextProvider)`**，实现里提供 `getUserId()`、`isDebugMode()`、远端偏好同步的 `postRemotePreferences` / `getRemotePreferences` 等。本仓库示例见 **`app-math/.../application/tasks/PreferencesTask.initPreferences`**。

未初始化则 `getGlobal()` / `getCurrent()` 行为不可靠，新增代码应先确认工程已执行初始化。

## `getGlobal()` / `getCurrent()` 返回什么

二者均返回 **`IPreferences`**（同一套读写 API）。下面 **`prefs`** 指 `Preferences.getGlobal()` 或 `Preferences.getCurrent()`，按场景二选一即可。

## `IPreferences` 类型与 API（本仓库已出现）

完整签名以依赖库 **`com.yangcong345.platform.preferences.IPreferences`** 为准；下表为**本仓库真实调用里出现过的**读写形态。

| 类型 | 读 | 写 |
|------|----|----|
| `String` | `prefs.getString(key)`、`prefs.getString(key, default)` | `prefs.putString(key, value)` |
| `Boolean` | `prefs.getBoolean(key, default)` | `prefs.putBoolean(key, value)` |
| `Int` | `prefs.getInt(key)`、`prefs.getInt(key, default)` | `prefs.putInt(key, value)` |
| `Long` | `prefs.getLong(key, default)` | `prefs.putLong(key, value)` |
| `Float` | `prefs.getFloat(key, default)` | `prefs.putFloat(key, value)` |
| `Parcelable` | `prefs.getParcelable(key, SomeClass::class.java)`（可空） | `prefs.putParcelable(key, parcelable)` |
| `JSONObject` | `prefs.getJSONObject(key, JSONObject())` 等 | `prefs.putJSONObject(key, jsonObject)` |

**说明**：本仓库检索**未**发现对 `Double`、`StringSet` 等 API 的用法；若业务需要，先查 **`IPreferences` 源码**再写，避免臆测重载。

## `Preferences.getGlobal()`

- **语义**：全局一份存储，**不随用户切换而变**（设备级、全应用共用、调试开关、云端偏好快照名等）。
- **本仓库示例**：`getRemotePreferences()` 拉取列表后，将 map 序列化写入  
  `Preferences.getGlobal().putString(CloudPreferences.CLOUD_PREFERENCES_NAME, Gson().toJson(map))`（见 `PreferencesTask`）。

## `Preferences.getCurrent()`

- **语义**：**当前用户 / 当前偏好上下文**下的存储（与用户、学习状态、业务会话相关的键）。
- **本仓库示例**：`UserCenterPresenter` 等处用 `getInt(KeyMeta.KEY_LAST_STAGE_ID, …)`；构造需要 `IPreferences` 时传入 **`Preferences.getCurrent()`**（如 `UserCenterFragment` → `UserCenterPresenter`）。

## 选用原则（简要）

| 场景 | 使用 |
|------|------|
| 与用户、年级、学科、学习进度等强相关 | `getCurrent()` |
| 全应用唯一、与用户无关或云端快照总表 | `getGlobal()` |

具体 key 名以业务模块与 `KeyMeta` 等既有常量为准；**无先例时先问用户**。

## 本 skill 不覆盖

- **`Prefrences2`**、其它封装类：除非本仓库已有同类用法，不臆测。
- 业务含义、埋点、具体 key 命名：按产品与现有代码，不写入通用 skill。
