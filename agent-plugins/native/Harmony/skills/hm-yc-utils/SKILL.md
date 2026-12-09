---
name: hm-yc-utils
description: >-
  HarmonyOS 项目 @yangcong/utils 工具库使用指南。编写或生成代码涉及字符串、JSON、文件、网络、设备、UI 尺寸、权限、加密、剪贴板、Toast、日志等通用能力时，必须先查本 skill 选用已有方法，禁止重复实现。Use when implementing utilities, helpers, or common logic in HarmonyOS/ArkTS code.
---

# YC Utils 工具库

## 强制规则

1. **先查后用**：实现任何通用能力前，先查「常用兜底模式」和「场景速查」。
2. **禁止重复造轮子**：不得新建与库中功能等价的工具函数、扩展方法或 Helper 类。
3. **统一导入**：从 `@yangcong/utils` 导入，与项目现有写法一致。
4. **对齐项目惯例**：本项目高频写法优先于库中低频 API（见「项目惯例」）。
5. **仍无覆盖时**：才允许新增本地工具，并在 PR/说明中注明「库中无对应 API」及已检索的类名。

## 编写代码前检查清单

```
- [ ] 路由/Bridge/网络参数是否需要 as ?? 默认值？
- [ ] 业务字段是否需要 YCStringUtil.isEmpty / isNotEmpty？
- [ ] 是否需要组合 user 模块（getUserInfoSync、getToken）与 YCUrlUtil？
- [ ] 失败时是否需要 YCToastManager 提示？
- [ ] 对应 YC* 类是否已有方法？（见场景速查）
- [ ] 确认无覆盖后才考虑新增
```

## 常用兜底模式（按项目使用频率）

以下为 YCMathHarmony 项目内实际高频模式，编写代码时优先套用。

### 1. 路由 / Bridge / 页面参数（最高频）

项目约定用 `as` + `??`，**不用** `YCStringUtil.toStr`（库有，项目未用）。

```typescript
this.workId = this.params['workId'] as string ?? ''
this.fromPageName = this.params.fromPageName as string ?? ''
```

Boolean 参数（Web / 路由层高频，搜 `YCWebParams` 对齐）：

```typescript
parameters['c_hideNavigation'] = YCStringUtil.convertToBoolean(params['c_hideNavigation']) ?? false
parameters['c_canBack'] = YCStringUtil.convertToBoolean(params['c_canBack']) ?? true
```

### 2. 字符串判空（第二高频，70+ 文件）

```typescript
if (YCStringUtil.isEmpty(url)) {
  return
}
if (YCStringUtil.isNotEmpty(nickname)) {
  // ...
}
```

配置 URL 为空时给 fallback：

```typescript
let url = YCUrlConfigManager.getUrl(YCUrlKeyMath.KEY_USER_CENTER)
if (YCStringUtil.isEmpty(url)) {
  url = YCAppNetConfig.BASE_H5_URL + '/middle-resident/user-center'
}
```

### 3. 用户信息 + URL 拼接（跨模块高频）

配合 `user` 模块，拼 H5 / 接口 URL 时常用：

```typescript
import { YCUserInfoManager } from 'user'
import { YCUrlUtil, YCStringUtil } from '@yangcong/utils'

const userId = YCUserInfoManager.getUserInfoSync()?.id ?? ''
const token = YCUserInfoManager.getToken() // 无 token 返回 ''
let url = YCUrlUtil.addQuery(baseUrl, 'token', token)
url = YCUrlUtil.addQuery(url, 'userId', userId)
```

登录态判断：`YCUserInfoManager.isLogged()`。

### 4. 操作失败提示（80+ 文件）

```typescript
YCToastManager.showShort('操作失败')
```

### 5. ViewModel 安全执行（约 10 个 ViewModel）

同步逻辑可能抛错时，用 `catchException` 包裹（项目未用 `catchExceptionR`）：

```typescript
catchException(() => {
  // 解析、赋值等
})
```

### 6. 网络 / 环境兜底（中频）

```typescript
if (!YCNetworkUtil.isConnected()) {
  return
}
YCDateUtil.getCurrentTime()
YCAppEnvironmentUtil.getInstance().isDebugMode()
```

### 7. 判空工具选型

| 场景 | 选用 |
|------|------|
| 通用字符串判空 | `YCStringUtil.isEmpty` / `isNotEmpty`（优先） |
| user 模块本地存储读取 | `StrUtil.isBlank`（`@yunkss/eftool`，与 YCStringUtil 并存） |
| 前缀匹配 | 原生 `str.startsWith('xxx')`（项目惯例；库有 `YCStringUtil.startsWith` 但未用） |

## 场景速查（需求 → 选用）

| 需求 | 选用 |
|------|------|
| 路由/Bridge 参数默认值 | `params['key'] as string ?? ''`（见上方兜底模式） |
| 字符串判空 / 非空 | `YCStringUtil.isEmpty` / `isNotEmpty` |
| 任意值转 boolean + 默认 | `YCStringUtil.convertToBoolean(value) ?? defaultValue` |
| 字符串 ↔ Uint8Array | `YCStringUtil.stringToUint8Array` / `uint8ArrayToString` |
| URL host / query 解析与拼接 | `YCStringUtil.queryURLHost` / `hasURLQueryParam` / `appendURLQueryParam` / `replaceURLQueryParam` / `removeQueryParameterFromUrl` |
| URL 增删改 query（简单） | `YCUrlUtil.addQuery` / `addOrReplaceQuery` / `deleteQuery` / `hasKey` |
| URL 增删改 query（Map 批量） | `YCUrlUtil.addQueryMap` / `addOrReplaceQueryMap` |
| URL 特殊字符转义 | `YCUrlUtil.getSafeUrl` |
| Toast 提示 | `YCToastManager.showShort` / `showLong` / `show` |
| 本地调试日志（hilog） | `YCLog.init` + `log` / `debug` / `info` / `warn` / `error` |
| 远程诊断日志上云 | `YCRemoteLog`（yc-log，`category` + `eventKey`） |
| 安全捕获异常 | `catchException`（ViewModel 同步块） |
| Map ↔ JSON / Record | `YCJSONUtil.mapToJson` / `jsonToMap` / `map2Record` / `record2map` |
| Map 合并 | `YCMapUtil.merge` / `mergeNoCover` |
| 数组 find/filter/any | `YCArrayHelper.findFirst` / `findLast` / `filter` / `any` / `getFirstOrNull` |
| 当前时间戳 / 格式化 | `YCDateUtil.getCurrentTime` / `formatTime` |
| 随机数 / UUID | `YCRandomUtil.generateUUID36` / `generateUUID32` / `generateRandomUUID` |
| Base64 编解码 | `YCBase64Util.encodeBase64String` / `decodeBase64ToString` |
| AES128 加解密 | `YCAes128Util.aes_encrypt_128` / `aes_decrypt_128` |
| RSA / AES（回调或异步） | `YCCipherUtil.rsaEncrypt` / `aesAsyncEncrypt` / `aesAsyncDecrypt` |
| 文件路径 / 读写 / 复制 / 删除 | `YCFileUtil`（`getFilesDirPath` / `readText` / `writeEasy` / `access` 等） |
| 文件大小格式化 | `YCFormatter.formatFileSize` 或 `YCFileUtil.getFormatFileSize` |
| 图片/base64/ArrayBuffer 写文件 | `YCImageFileUtil.base64WriteToFile` / `pixelMapWriteToFile` / `compressImageToSize` |
| 简单文件下载（无队列/断点） | `YCSimpleDownloadUtil.downloadFile` |
| HTTP 接口请求 | `YCNetClient`（hm-yc-network） |
| 网络连通性检测 | `YCNetworkUtil.isConnected`（本库，非 HTTP 客户端） |
| 视频/PDF 缓存、下载队列 | `@yangcong/download`（hm-yc-download） |
| 扫码 / 生码 / 相册识码 | `YCScanUtil.startScanForResult` / `generateBarcode` / `onPickerScanForResult` |
| 剪贴板读写 | `YCPasteboardUtil.setDataText` / `getDataStr` / `hasData` / `clearData` |
| 关键资产存储（密钥等） | `YCAssetStore.set` / `get` / `has` / `remove` |
| 网络是否可用 / 监听 | `YCNetworkUtil.isConnected` / `register` / `unregister` |
| 网络类型 / 运营商 | `YCConnectionUtil.getNetBearType` / `getOperatorName` |
| 设备 ID / 是否平板 / 振动 | `YCDeviceUtil.getDeviceId` / `isPad` / `startVibration` |
| 屏幕宽高 / 安全区 / 横竖屏 | `YCScreenUtils.getScreenWidthVp` / `getScreenSafeRect` / `currentScreenIsPortrait` |
| 折叠屏状态 | `YCDisplayUtil.isFoldable` / `getFoldStatus` / `onFoldStatusChange` |
| 断点适配 | `YCBreakpointSystem.getInstance().register()` + `getCurrentBreakpoint()` + `BreakpointListener` |
| 状态栏 / 导航栏 / 软键盘 | `YCStatusBarUtil` / `YCNavigationBarUtil` / `YCKeyBoardUtil` |
| Context / Window / 回桌面 | `YCAppInfoUtil.getContext` / `getMainWindow` / `returnHome` |
| 跳转系统设置 | `YCAppInfoUtil.toAppSetting` / `YCPermissionManager.openApplicationSetting` |
| 权限申请 / 检查 | `YCPermissionManager.requestPermission` / `checkPermission` |
| 调试/发布环境判断 | `YCAppEnvironmentUtil.getInstance().isDebugMode()` / `getEnvironment()` |
| 检查微信 / 支付宝是否安装 | `YCCheckInstalled.isWXAppInstalled` / `isAliPayAppInstalled` |
| 自定义字体 | `YCFontType`（UI 高频）+ `YCFontManager.registerFont` |
| 应用前后台生命周期 | `YCProcessLifecycleOwner.get().addObserver()` |
| 可观察数组（UI 刷新） | `ObservedArray<T>` |
| 页面路由装饰器占位 | `YCRouterPlugin`（`@yangcong/utils`）；hvigor 编译插件见 hm-yc-router |

### 低频 API（库有、本项目少用，非必要不优先）

`YCStringUtil.toStr`、`catchExceptionR`、`YCNumberUtil`、`YCObjectUtil.deepCopy`、`DoubleClickUtil`、`YCClickUtil`、`ycSize`/`phoneSize`/`padSize`、`YCPasteboardUtil` 读权限流程。

## 常用导入示例

按项目实际频率：

```typescript
import {
  YCStringUtil,
  YCToastManager,
  YCUrlUtil,
  YCLog,
  YCDateUtil,
  YCAppEnvironmentUtil,
  YCNetworkUtil,
  catchException,
  YCFontType,
} from '@yangcong/utils'
```

## 工具选型

- **屏幕像素尺寸、安全区、横竖屏、方向**：优先 `YCScreenUtils`
- **折叠屏专用 API（FoldStatus、DisplayMode）**：`YCDisplayUtil`
- **断点字符串（sm/md/lg）**：`YCBreakpointSystem`
- **Context 依赖能力**（权限、Toast、文件路径等）：需先在 Ability 中调用 `YCAppInfoUtil.updateContext` / `updateWindowStage`

## 详细 API

低频类或未列出的方法，查 [reference.md](reference.md)（40+ 工具类完整签名）。

