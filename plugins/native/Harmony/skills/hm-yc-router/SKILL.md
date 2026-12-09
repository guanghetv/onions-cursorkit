---
name: hm-yc-router
description: >-
  HarmonyOS 项目 @yangcong/router 路由 SDK 使用指南。涉及页面跳转、路由注册、参数传递、页面栈管理、WebView 跳转、自定义路由时，必须先查本 skill 选用正确 API，禁止自行封装等价路由逻辑。Use when implementing navigation, page routing, deep links, or stack management in HarmonyOS/ArkTS code.
---

# YC Router 路由库

> 包名：`@yangcong/router`  
> 导入：`import { YCRouter, YCRouterModel, YCRouterError } from '@yangcong/router'`

## 强制规则

1. **统一跳转**：`YCRouter.routerUrl({ url, params, ... })`；原生 URL 前缀默认 `ycmath://yangcong345.com/{builderName}`，可用 `YCRouter.setSchemePrefix` 覆盖（须在 `createRouter` / `routerUrl` 之前）；`https://` 自动转 WebView（内部走当前 prefix 的 `webView`）。
2. **页面注册**：`@YCRouterPlugin('name')`（页面从 `@yangcong/utils` 导入占位装饰器）+ hvigor `@guanghe-pub/hmrouter-plugin` + `build()` 内 `NavDestination()`。
3. **参数读取**：`this.params['key'] as string ?? ''`（配合 hm-yc-utils，不用 `YCStringUtil.toStr`）。
4. **禁止重复封装**：不得新建等价 Router 工具类；业务重定向用 `addRouter`（App 启动注册，搜 `RouterRedirectListManager`）。
5. **init 一次**：Entry/Launch 页 `YCRouter.createRouter(YCRouter.ENTRY_HAP, stack)` + `Navigation.navDestination`。

## 常用写法

**跳转（最高频）**：

```typescript
YCRouter.routerUrl({
  url: 'ycmath://yangcong345.com/MinePage?from=home',
  params: { fromPageName: 'home' },
  isAnimate: true,
})
// WebView：url 直接用 https://，params 传 c_title、c_hideNavigation、c_canBack 等
```

**新建页面**：

```typescript
// hvigorfile.ts
import { YCRouterPlugin } from '@guanghe-pub/hmrouter-plugin'
plugins: [YCRouterPlugin('har')]

// 页面（装饰器从 utils 导入；YCRouter 从 @yangcong/router 导入，勿写深路径）
import { YCRouterPlugin } from '@yangcong/utils'
import { YCRouter } from '@yangcong/router'

@YCRouterPlugin('MinePage')
@Component
export struct MinePage {
  params: Record<string, Object> = {}
  build() {
    NavDestination() { /* ... */ }
      .onBackPressed(() => { YCRouter.pop(); return true })
  }
}
```

**Entry 初始化**：

```typescript
// 非学生端（如教师端）在 createRouter 之前设置
YCRouter.setSchemePrefix('ycteacher://yangcong345.com')
YCRouter.createRouter(YCRouter.ENTRY_HAP, this.entryHapRouter)
// Navigation(...).navDestination((name, param) => YCRouter.getBuilder(name).builder(param))
```

**栈操作**：

```typescript
YCRouter.pop()                        // 返回
YCRouter.pop(resultMap, false)        // 带结果、无动画
YCRouter.popToName('homePage')
YCRouter.removeByName('loginPage')    // 登录成功后清栈常用
YCRouter.removeByPageUUID(pageUUID)
YCRouter.clear()
```

**页面回调**：

```typescript
// 跳转方
YCRouter.routerUrl({
  url: '...',
  pageDataCallback: (data) => { /* 目标页 callPageBlock 触发 */ },
  backPageCallback: (result) => { /* 目标页 pop 时 */ },
})
// 目标页
YCRouter.callPageBlock(this.params['pageUUID'] as string ?? '', { result: 'ok' })
```

**自定义路由 addRouter**（App 启动，搜 `APPRouterConfigManager`）：

```typescript
YCRouter.addRouter('bindPhone', (config) => {
  config.url = targetUrl
  YCRouter.routerUrl(config)
})
// URL path 第一段 = addRouter 的 name
```

**屏幕方向**：

```typescript
YCRouter.updateScreenOrientationByPageUUID(pageUUID, window.Orientation.PORTRAIT)
```

## 场景速查

| 需求 | 选用 |
|------|------|
| 跳转原生页 | `routerUrl({ url: '{schemePrefix}/{Name}?...', params })`，默认 schemePrefix 为 `ycmath://yangcong345.com` |
| 跳转 H5 | `routerUrl({ url: 'https://...', params: { c_title, ... } })` |
| 设置 scheme | `setSchemePrefix('ycteacher://yangcong345.com')`（教师端；学生端可不调） |
| 注册新页面 | `@YCRouterPlugin` + hvigor plugin + `NavDestination` |
| 初始化 | `createRouter(ENTRY_HAP, stack)` + `navDestination` |
| 返回 / 清栈 | `pop` / `popToName` / `removeByName` / `clear` |
| 页面间回调 | `pageDataCallback` + `callPageBlock`；pop 回传 + `backPageCallback` |
| 业务 URL 重定向 | `addRouter('name', callback)` |
| pageUUID | `this.params['pageUUID']`（路由自动注入） |
| 路由拦截 / willShow 监听 | 搜 `YCRouterInterceptor` / `WillShowInterceptionShowCallback` |

## 错误码

| code | 含义 |
|------|------|
| 100001 | url 为空 |
| 100002 | url 不合法（须当前 `schemePrefix` 或 `https`） |
| 100005 | 页面不存在（检查 @YCRouterPlugin 名与 URL path） |
| 100006 | 未用 NavDestination |

## API 一览

| 方法 | 说明 |
|------|------|
| `createRouter(name, NavPathStack)` | 注册路由栈 |
| `setSchemePrefix(prefix)` | 设置原生 scheme 前缀；默认 `ycmath://yangcong345.com` |
| `getSchemePrefix()` | 读取当前 scheme 前缀 |
| `getBuilder(name).builder(param)` | navDestination 构建页面 |
| `routerUrl(info)` | 统一跳转；字段：`url`、`params`、`isAnimate`、`successCallback`、`failureCallback`、`pageDataCallback`、`backPageCallback` |
| `addRouter(name, callback)` | 自定义路由 |
| `callPageBlock(pageUUID, params)` | 触发 pageDataCallback |
| `pop(params?, animator?)` | 弹出栈顶 |
| `popToName` / `clear` | 回到指定页 / 清空 |
| `removeByName` / `removeByIndex` / `removeByPageUUID` | 移除页面 |
| `getAllPathName` / `getSize` / `getIndexByName` | 栈查询 |
| `updateScreenOrientationByPageUUID` | 设置页面方向 |

> `YCRouterInfoConfig` 等未从 Index 导出；`addRouter` 回调用 `(config) =>`，需 import 时搜仓库已有写法。
