---
name: hm-yc-switchconfig
description: >-
  HarmonyOS 项目 @yangcong/switchconfig 远程开关配置 SDK 使用指南。涉及拉取服务端开关、TabBar/H5/白名单/更新/横竖屏/灰度等配置时，必须先查本 skill 选用 SwitchConfigManager，禁止自行请求 configByKey 或重复解析开关 JSON。Use when implementing remote feature flags, switch config, tab bar config, or app update config in HarmonyOS/ArkTS code.
---

# YC SwitchConfig 开关配置库

> 包名：`@yangcong/switchconfig`  
> 导入：`import { SwitchConfigManager } from '@yangcong/switchconfig'`

## 强制规则

1. **统一入口**：远程开关只用 `SwitchConfigManager`；禁止业务层直接请求 `/backend_config/configByKey`。
2. **先拉取再用**：App 启动 `requestConfig()` 后再读各 getter（搜 `SwitchConfigTask`）；未拉取前 `switchConfig` 可能为空。
3. **禁止重复封装**：不得新建等价 ConfigManager；新增开关类型在 `registerConfigApp` 或对应模块消费 getter。
4. **依赖链**：`requestConfig` 依赖 `YCAppStoreManager.onCreate()`（hm-yc-preference）；网络请求走 `YCNetClient`（hm-yc-network）。
5. **H5 URL 配置**：`getH5Config()` 供 `urlconfig` 模块拉 H5 地址表，业务拼页 URL 用 `YCUrlConfigManager`，不混用本 SDK。

## API 一览

| 方法 | 说明 |
|------|------|
| `requestConfig()` | 拉远程开关并写本地缓存（Promise<Map>） |
| `getLocalConfig()` | 从本地 KV 恢复 `switchConfig`（一般随 requestConfig 内部调用） |
| `getWhiteList()` | 白名单 `whitelist` |
| `getTabBarConfig()` | 底部 Tab `tabBarConfig` |
| `getH5Config()` | H5 地址表 `webpageConfig`（含 url、md5） |
| `getUpdateInfo()` | 应用更新 `appUpdateInfo` |
| `getFoldConfigInfo()` | 折叠屏黑名单 `foldConfig` |
| `getYCMInfo()` | 视频自定义格式 `videoCustomFormat` |
| `getProxyServer()` | 资源代理 `proxyServer` |
| `getDebugUserIds()` | H5 调试用户 `debugUserIds` |
| `isSupportLandscape()` | 是否支持横屏（读 `supportLandscape.supportV2`） |
| `switchConfig` | 原始 Map，仅当无 getter 时用（如 `distanceProtect`） |

## 常用写法

**App 启动（一次）**：

```typescript
import { SwitchConfigManager } from '@yangcong/switchconfig'

// 搜 SwitchConfigTask：先 YCAppStoreManager.onCreate，再 requestConfig，再 registerConfigApp
YCAppStoreManager.onCreate().then(() => {
  SwitchConfigManager.requestConfig().then(() => {
    // 将开关写入 Preference / 播放器 / 下载等
  })
})
```

**业务读取（requestConfig 之后）**：

```typescript
// Tab 配置
let tabConfig = SwitchConfigManager.getTabBarConfig() as TabConfig

// 版本更新
let updateInfo = SwitchConfigManager.getUpdateInfo()

// 横屏开关
if (SwitchConfigManager.isSupportLandscape()) { /* ... */ }

// 白名单
let white = SwitchConfigManager.getWhiteList()
let enable = white['enable'] as boolean ?? false

// 折叠屏 WebView 黑名单
let fold = SwitchConfigManager.getFoldConfigInfo()

// 无专用 getter 的字段
let distanceProtect = SwitchConfigManager.switchConfig['distanceProtect'] as Record<string, Object>
```

**灰度类配置（项目惯例）**：`getYCMInfo()` / `getProxyServer()` 等常含 `v1`/`v2`、`isOpen`、`openPercent`、`disableDevices`、`testUsers`，解析后写入 `YCPreference` 或播放器全局配置，对齐 `SwitchConfigTask.registerConfigApp`。

## 场景速查

| 需求 | 选用 |
|------|------|
| 拉取/刷新远程开关 | `SwitchConfigManager.requestConfig()` |
| 底部 Tab 配置 | `getTabBarConfig()` |
| H5 页面 URL 表 | `getH5Config()` → `urlconfig` 的 `YCUrlConfig` |
| 应用更新弹窗 | `getUpdateInfo()` |
| Web 域名白名单 | `getWhiteList()` |
| 是否支持横屏 | `isSupportLandscape()` |
| 折叠屏不重载 URL | `getFoldConfigInfo()` |
| 视频 YCM / 代理 / H5 调试 | `getYCMInfo()` / `getProxyServer()` / `getDebugUserIds()` |
| 新开关落地 | 扩展 `SwitchConfigTask.registerConfigApp` 或模块内读 getter |

## 与相关模块协作

| 场景 | 选用 |
|------|------|
| 本地缓存开关 JSON | `YCAppStoreManager`（hm-yc-preference） |
| 开关解析后持久化 | `YCPreference.put/get` |
| 拼业务 H5 URL | `YCUrlConfigManager` + `YCUrlKeyMath`（urlconfig 模块） |
| 设备 ID / 灰度 | `YCDeviceUtil.getDeviceId()`（hm-yc-utils） |
| 用户信息 | `YCUserInfoManager` |
| 拉取远程开关 HTTP | `SwitchConfigManager.requestConfig`（hm-yc-network 初始化后） |
