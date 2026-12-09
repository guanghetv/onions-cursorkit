---
name: hm-yc-preference
description: >-
  HarmonyOS 项目 @yangcong/preference 本地存储 SDK 使用指南。涉及键值偏好读写、用户级/全局存储、大数据 KV 存储、Bridge 偏好接口时，必须先查本 skill 选用正确 API，禁止自行封装等价 SP/KV 工具。Use when implementing local storage, preferences, key-value persistence, or YCAppStoreManager in HarmonyOS/ArkTS code.
---

# YC Preference 偏好存储库

> 包名：`@yangcong/preference`  
> 导入：`import { YCPreference, YCAppStoreManager, YCPreferencesProvider, PreferenceValueType } from '@yangcong/preference'`

## 强制规则

1. **先 init**：App 启动调用 `YCPreference.init(provider)`（搜 `PreferenceTask`），未 init 会抛错。
2. **统一入口**：小数据用 `YCPreference.get/put/delete`；大字符串 JSON 用 `YCAppStoreManager`（仅 string）。
3. **isUserRelated 与读写一致**：存时 `true`/`false` 什么，读时必须相同；H5 侧 `type === 0` 为全局，非 0 为用户级。
4. **get 默认值类型要对**：第三个参数既是默认值，也用于类型推断，须与存储类型一致（`as` 断言读取）。
5. **禁止重复封装**：不得新建等价 SP Helper；复杂对象存 JSON 字符串。

## 选型：用哪个 API

| 场景 | 选用 |
|------|------|
| 开关、配置、灰度、MD5 缓存、App 级标记 | `YCPreference`，`isUserRelated = false` |
| 跟用户走的数据（倍速、纠学历史、章节缓存） | `YCPreference`，`isUserRelated = true` |
| 大 JSON（用户信息、Auth、脚本列表） | `YCAppStoreManager.put/get`（string） |
| 自定义 preference 分组 | `put/get` 第 4 参数 `preferenceName` |
| H5 读写偏好 | Bridge `browserGetStringPreference` / `browserPutStringPreference`（见下方） |

## 常用写法

**初始化（App 层一次）**：

```typescript
YCPreference.init({
  getUserId: () => YCUserInfoManager.getUserInfoSync()?.id ?? 'userID'
})
// 大数据 KV：YCAppStoreManager.onCreate()（搜 SwitchConfigTask）
```

**读写（最常用）**：

```typescript
// 全局
YCPreference.put(false, 'showExercise', true)
let show = YCPreference.get(false, 'showExercise', false) as boolean

// 用户级
YCPreference.put(true, 'openBarrage', false)
let open = YCPreference.get(true, 'openBarrage', false) as boolean

// 自定义分组名
YCPreference.put(false, 'bottom_config_key', json, 'bottom_sp_name')
let cache = YCPreference.get(false, 'bottom_config_key', '', 'bottom_sp_name') as string

// 删除
YCPreference.delete(false, key)
YCPreference.clearPreference(YCPreference.PREFERENCE_NAME_USER, false)
```

**大数据 KV（仅 string，异步）**：

```typescript
YCAppStoreManager.put('LOCAL_USER_INFO_KEY', JSON.stringify(data))
let json = await YCAppStoreManager.get('LOCAL_USER_INFO_KEY')
```

**H5 偏好（Bridge，底层仍是 YCPreference）**：

- **读** `browserGetStringPreference`：`key`、`defaultValue`（string）、`type`（0=全局，非 0=用户级）
- **写** `browserPutStringPreference`：`key`、`value`（**仅 string**）、`type`（同上）

原生 handler 内等价于：

```typescript
YCPreference.get(type === 0, key, defaultValue)
YCPreference.put(type === 0, key, value)
```

## 支持类型

`PreferenceValueType`：`number | string | boolean | Array<number|string|boolean> | Uint8Array | Map<string, ESObject>`

Map 会序列化为 JSON 存储；复杂对象建议 `JSON.stringify` 后以 string 存。

## API 一览

| API | 说明 |
|-----|------|
| `YCPreference.init(provider)` | 初始化，`provider.getUserId()` 供用户级 key 隔离 |
| `YCPreference.put(isUserRelated, key, value, preferenceName?)` | 写入 |
| `YCPreference.get(isUserRelated, key, defaultValue, preferenceName?)` | 读取，defaultValue 类型须匹配 |
| `YCPreference.delete(isUserRelated, key, preferenceName?)` | 删 key |
| `YCPreference.clearPreference(preferenceName, isUserRelated)` | 清空分组 |
| `YCPreference.PREFERENCE_NAME_USER` | 默认分组名 `"yc_preference_user"` |
| `YCAppStoreManager.onCreate()` | 初始化 KV（Promise） |
| `YCAppStoreManager.put(key, string)` | 写大 string |
| `YCAppStoreManager.get(key)` | 读大 string（Promise） |

## 场景速查

| 需求 | 选用 |
|------|------|
| 功能开关 / 灰度 / 调试后门 | `put/get(false, key, default)` |
| 用户偏好（换账号应隔离） | `put/get(true, key, default)` |
| 存 UserInfo / Auth 等大 JSON | `YCAppStoreManager` + `JSON.stringify` |
| 多 preference 文件 | 第 4 参数 `preferenceName` |
| 对象持久化 | `JSON.stringify` → string 存 Preference 或 AppStore |
| H5 读写偏好 | `browserGet/PutStringPreference`，仅 string，`type` 0=全局 |

## 与 hm-yc-utils / user 协作

| 场景 | 选用 |
|------|------|
| init 取 userId | `YCUserInfoManager.getUserInfoSync()?.id` |
| AppStore 需 Context | 先 `YCAppInfoUtil.updateContext`（SwitchConfigTask 时机） |
| 读 string 判空 | `YCStringUtil.isEmpty` / `isNotEmpty` |
