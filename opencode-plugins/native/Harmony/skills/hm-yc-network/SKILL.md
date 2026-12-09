---
name: hm-yc-network
description: >-
  HarmonyOS 项目 @yangcong/okhttpnet 网络 SDK 使用指南。涉及 HTTP 请求、接口初始化、环境域名、Token 注入、YCAppNetConfig 拼 URL 时，必须先查本 skill，禁止自建等价 HttpClient 或重复封装请求层。Use when implementing API calls, REST requests, network init, or base URL configuration in HarmonyOS/ArkTS code.
---

# YC Network（OkHttpNet）

> 包名：`@yangcong/okhttpnet`  
> 导入：`import { YCNetClient, YCAppNetConfig, YCNet, YCNetTask, YCNetProvider } from '@yangcong/okhttpnet'`

## 强制规则

1. **业务请求统一**：`YCNetClient.get` / `post` / `put` / `delete`（相对 path + 可选 `YCNetConfig`）。
2. **启动初始化一次**：`YCNet.setProvider` + `YCNetTask.initNet(context)`（搜 `NetworkConfig.config`、`YCAppStartManger`）；环境切换后调 `YCAppNetConfig.updateNetEnvironment()`（搜 `EnvironmentTask`）。
3. **禁止深路径**：从 `@yangcong/okhttpnet` 导入 Index 导出；拦截器调整搜 `NetworkConfig`（如 `YCEncryptionInterceptor` 未从 Index 导出）。
4. **与 hm-yc-download 分工**：大文件/离线队列下载用 `@yangcong/download`；接口 JSON 用本库。
5. **底层 http**：`@yangcong/http` 由本库封装，业务勿直接 new `HttpClient`。

## 场景速查

| 需求 | 选用 |
|------|------|
| GET 接口 | `YCNetClient.get<T>(path, config?)` |
| POST  body | `YCNetClient.post<D, R>(path, data, config?)` |
| PUT / DELETE | `YCNetClient.put` / `delete` |
| 原始字符串响应 | `getOfString` / `postOfString` / `putOfString` |
| 多域名 | `config.baseURL = YCAppNetConfig.BASE_*` |
| 自定义 Header / Query | `config.headers` / `config.params` |
| 拼 H5 / 埋点等完整地址 | `YCAppNetConfig.BASE_H5_URL` 等（配合 hm-yc-utils `YCUrlUtil`） |
| App 网络初始化 | `NetworkConfig.config()` |
| 切换测试/正式环境 | `YCAppNetConfig.updateNetEnvironment()` |
| 文件下载队列 | hm-yc-download（非 `getOfString` 下大文件） |

## 初始化（App 层）

```typescript
import { YCNet, YCNetProvider, YCNetTask, YCAppNetConfig } from '@yangcong/okhttpnet'
import { YCUserInfoManager, YCUserIdentity } from 'user'
import { YCAppInfoUtil, YCAppEnvironmentUtil } from '@yangcong/utils'

let provider: YCNetProvider = {
  getUserToken: () => YCUserInfoManager.getToken(),
  onUserTokenUpdated: (token) => YCUserInfoManager.saveToken(token),
  getUserIdentity: () => YCUserIdentity.getInstance().userIdentity,
  isDebug: () => YCAppEnvironmentUtil.getInstance().isDebugMode(),
  onUserLoginOut: () => { /* 登出清栈、跳登录，对齐 NetworkConfig */ },
}
YCNet.setProvider(provider)
YCNetTask.initNet(YCAppInfoUtil.getContext())

// 环境变更后（EnvironmentTask）
YCAppNetConfig.updateNetEnvironment()
```

## 常用请求（项目惯例）

```typescript
import { YCNetClient, YCNetConfig, YCAppNetConfig } from '@yangcong/okhttpnet'

// 默认 BASE_API_URL（initNet 时 setBaseUrl）
let list = await YCNetClient.get<HomeworkResponse>('/student/homework/...')

// 指定域名 + Header
let config: YCNetConfig<null> = {
  baseURL: YCAppNetConfig.BASE_TEACHER_API_URL,
  headers: { uid: userId },
}
await YCNetClient.get<UserTextBook>('/study/statistics/user/textbook', config)

// POST
await YCNetClient.post<RequestBody, ResponseBody>('/api/client/redeem/consume', request)

// DELETE
await YCNetClient.delete(`/favorite/video/screenshot/${id}`, null)

// 绝对 URL（少见）
await YCNetClient.get<Record<string, object>>(
  `${YCAppNetConfig.BASE_KITTY_RESOURCE_API_URL}/videoBase/getHlsEncryptSalt`)
```

失败处理：Promise `reject`；无网时 SDK 内可能 `YCToastManager.showShort`（hm-yc-utils）。

## YCNetConfig 常用字段

| 字段 | 说明 |
|------|------|
| `baseURL` | 覆盖默认 `BASE_API_URL` |
| `headers` | 额外请求头 |
| `params` | URL query |
| `data` | POST/PUT body（由 `post` 第二参也可传） |
| `isRetry` / `retryCount` | 失败重试 |
| `cacheType` | 缓存策略（枚举在 `YCNetClient` 同文件，Index 未单独导出时用字面量或搜 demo） |

## YCAppNetConfig 常用常量

初始化后通过 `updateNetEnvironment()` 赋值，业务只读：

| 常量 | 典型用途 |
|------|----------|
| `BASE_API_URL` | 主 API（initNet 默认 baseUrl） |
| `BASE_API_URL_NEW` | 新网关 |
| `BASE_H5_URL` | H5 页面根地址 |
| `BASE_TEACHER_API_URL` | 教师端 API |
| `BASE_TRACK_URL` | 埋点等 |
| `BASE_AI_API_URL` | AI 相关 |

完整 `BASE_*` 列表搜仓库 `YCAppNetConfig` 用法；拼业务 URL 用 `YCUrlUtil.addQuery`（hm-yc-utils）。

## Index 导出

| 导出 | 说明 |
|------|------|
| `YCNetClient` / `YCNetConfig` | 请求入口与配置 |
| `YCNet` / `YCNetBuild` | 底层客户端；`setProvider` / `initNet` |
| `YCNetTask` | `initNet(context)` 默认拦截器链 |
| `YCNetProvider` | Token、身份、登出回调 |
| `YCAppNetConfig` | 环境域名 + `updateNetEnvironment()` |
| `YCNetParams` / `YCNetHeader` | 请求参数类型 |

## 与相关 skill 协作

| 场景 | 选用 |
|------|------|
| Token / 登出 / 用户 | `YCUserInfoManager`、`YCRouter`（user / hm-yc-router） |
| 环境 debug | `YCAppEnvironmentUtil`、`EnvironmentTask`（hm-yc-utils） |
| Context | `YCAppInfoUtil.getContext()`（hm-yc-utils） |
| 离线文件下载 | `VideoDownloadHelper` + `@yangcong/download`（hm-yc-download） |
| URL query 拼接 | `YCUrlUtil`（hm-yc-utils） |
| 远程开关里的 H5 表 | `SwitchConfigManager.getH5Config()`（hm-yc-switchconfig） |
