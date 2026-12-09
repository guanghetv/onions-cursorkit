# @yangcong/utils API 参考

> 包名：`@yangcong/utils`  
> 导入：`import { ClassName } from '@yangcong/utils'`  
> 常用兜底模式与项目惯例见 [SKILL.md](SKILL.md#常用兜底模式按项目使用频率)。

---

## 全局函数

| 函数 | 说明 |
|------|------|
| `phoneSize(value, reference=750): string` | 手机设计稿尺寸 → lpx |
| `padSize(value, reference=1536): string` | Pad 设计稿尺寸 → lpx |
| `ycSize(phone_size, pad_size, reference=750): string` | 按设备类型（手机/Pad/折叠屏）自动选尺寸 |

---

## 通用工具

### YCStringUtil

| 方法 | 说明 |
|------|------|
| `stringToUint8Array(str)` | 字符串 → Uint8Array |
| `uint8ArrayToString(array)` | Uint8Array → 字符串 |
| `isNull(str)` | 是否为 null |
| `isEmpty(str)` | 是否为空（null/undefined/""） |
| `isNotEmpty(str)` | 是否非空 |
| `toStr(source, defaultValue="")` | 安全转字符串 |
| `startsWith(string, target, position=0)` | 前缀匹配 |
| `queryURLHost(url)` | 解析 host |
| `hasURLQueryParam(url, key)` | 是否含 query 参数 |
| `replaceURLQueryParam(url, key, value)` | 替换 query 参数 |
| `appendURLQueryParam(url, param, appendMode)` | 追加 query（支持 OVERRIDE/FIRST 规则） |
| `removeQueryParameterFromUrl(url, paramToRemove[])` | 移除 query 参数 |
| `convertToBoolean(value)` | 转 boolean，无法转换返回 null |

枚举 `YCURLQueryParamAppendMode`：`NO_RULE` | `OVERRIDE_RULE` | `FIRST_RULE`

### YCUrlUtil

| 方法 | 说明 |
|------|------|
| `addQuery(url, key, value)` | 无 key 才追加 |
| `addQueryMap(url, map)` | Map 批量追加（无 key 才加） |
| `addOrReplaceQuery(url, key, value)` | 追加或更新 |
| `addOrReplaceQueryMap(url, map)` | Map 批量追加或更新 |
| `hasKey(url, key)` / `hasKeyUrl(urlObj, key)` | 是否存在 param |
| `deleteQuery(url, key)` / `deleteQueryUrl(urlObj, key)` | 删除 param |
| `getSafeUrl(url)` | 转义特殊字符 |

### YCJSONUtil

| 方法 | 说明 |
|------|------|
| `mapToJson(map)` | Map → JSON 字符串 |
| `map2Record(map)` | Map → Record |
| `jsonToMap(jsonString)` | JSON → Map |
| `record2map(record)` | Record → Map |

### YCObjectUtil

| 方法 | 说明 |
|------|------|
| `deepCopy(obj)` | 深拷贝 |
| `assign(target, ...source)` | 对象合并 |

### YCArrayHelper

| 方法 | 说明 |
|------|------|
| `getFirstOrNull(arr)` | 首元素或 null |
| `findFirst(arr, predicate)` | 第一个匹配 |
| `findLast(arr, predicate)` | 最后一个匹配 |
| `filter(arr, predicate)` | 过滤 |
| `any(arr, predicate)` | 是否存在匹配 |
| `indexOfFirst(arr, predicate)` | 第一个匹配索引 |
| `indexOfLast(arr, predicate)` | 最后一个匹配索引 |

### YCMapUtil

| 方法 | 说明 |
|------|------|
| `merge(map1, map2)` | 合并（map2 覆盖 map1） |
| `mergeS(map1, map2)` | 合并（String key 版） |
| `mergeNoCover(map1, map2)` | 合并（不覆盖 map1 已有 key） |

### YCNumberUtil

| 方法 | 说明 |
|------|------|
| `isNumber(value)` | 是否数值 |
| `toInt(value, defaultValue=0)` | 转 int |
| `toFloat(value, defaultValue=0)` | 转 float |

### YCDateUtil

| 方法 | 说明 |
|------|------|
| `getCurrentTime()` | 当前时间戳 |
| `isDataOverdue(timestamp, duration)` | 是否过期 |
| `formatTime(timestamp, pattern)` | 格式化时间 |

### YCRandomUtil

| 方法 | 说明 |
|------|------|
| `randomInt()` | 随机 int |
| `randomLimit(limit)` | [0, limit) |
| `randomNumber(min, max)` | [min, max] |
| `randomBoolean()` | 随机 boolean |
| `randomStr(num, chars)` | 从 chars 随机取 num 位 |
| `randomChinese()` | 随机汉字 |
| `randomColor()` | 随机 hex 颜色 |
| `generateUUID36()` / `generateUUID32()` | UUID |
| `generateRandomUUID()` | RFC4122 v4 string UUID |
| `generateRandomBinaryUUID()` | RFC4122 v4 Uint8Array UUID |

### YCBase64Util

| 方法 | 说明 |
|------|------|
| `decodeBase64ToU8(str)` | 解码 → Uint8Array |
| `decodeBase64ToString(str)` | 解码 → string |
| `encodeBase64U8(arr)` / `encodeBase64String(str)` | 编码 |
| `encodeBase64U8ToSafe` / `encodeBase64StringToSafe` | URL Safe 编码 |
| `covertBase64ToSafe` / `covertBase64ToHM` | 安卓/鸿蒙互转 |

### YCAes128Util

| 方法 | 说明 |
|------|------|
| `aes_encrypt_128(content, key)` | AES128 加密 |
| `aes_decrypt_128(content, key)` | AES128 解密 |

### YCCipherUtil

| 方法 | 说明 |
|------|------|
| `rsaEncrypt(...)` / `rsaDecryptCallBack(...)` | RSA |
| `aesEncryptOfCallBack(...)` / `aesDecryptCallBack(...)` | AES 回调 |
| `aesAsyncEncrypt(...)` / `aesAsyncDecrypt(...)` | AES Promise |

### YCCatchException

| 函数 | 说明 |
|------|------|
| `catchException(func)` | 捕获异常，静默 |
| `catchExceptionR(func, defaultValue)` | 捕获异常，返回默认值 |

### YCClickUtil

| 方法 | 说明 |
|------|------|
| `throttle(func, wait)` | 节流 |
| `debounce(func, wait)` | 防抖 |

### DoubleClickUtil

| 方法 | 说明 |
|------|------|
| `isDoubleClick()` | 是否重复点击（默认间隔） |
| `isDoubleClickT(interval)` | 自定义间隔 |

### YCLog

| 方法 | 说明 |
|------|------|
| `init(isDebug)` | 初始化 |
| `log` / `debug` / `info` / `warn` / `error` / `fatal(message, tag?)` | 各级日志 |

### YCToastManager

| 方法 | 说明 |
|------|------|
| `show(message, duration)` | 自定义时长 |
| `showShort(message)` | 短 Toast |
| `showLong(message)` | 长 Toast |

### YCFileUtil（常用）

| 方法 | 说明 |
|------|------|
| `getFilesDirPath()` / `getCacheDirPath()` / `getTempDirPath()` | 目录路径 |
| `accessSync(path)` / `access(path)` | 文件是否存在 |
| `readTextSync(path)` / `readText(path)` | 读文本 |
| `writeEasy(path, content)` | 简单写入 |
| `mkdirSync` / `rmdirSync` / `unlinkSync` | 目录/文件操作 |
| `copy` / `copyFile` / `moveFile` | 复制移动 |
| `getFileName` / `getFilePath` / `getFileExtention` | 路径解析 |
| `getFormatFileSize(size)` | 格式化大小 |
| `getRawFileContentStrSync(name)` | 读 raw 资源字符串 |

> YCFileUtil 还包含更多 sync/async 成对方法，按需在本仓库搜索 `YCFileUtil` 对齐用法。

### YCImageFileUtil

| 方法 | 说明 |
|------|------|
| `base64WriteToFile(base64, outputPath)` | base64 → 文件 |
| `arrayBufferWriteToFile(ab, outputPath)` | ArrayBuffer → 文件 |
| `fileToArrayBuffer(filePath)` | 文件 → ArrayBuffer |
| `pixelMapTOArrayBuffer(pixelMap)` | PixelMap → ArrayBuffer |
| `pixelMapWriteToFile(pixelMap, filePath)` | PixelMap → 文件 |
| `downloadImageToFile(url, path)` | 下载图片 |
| `compressImageToSize(src, dest, maxSize)` | 压缩图片 |
| `checkAndDeleteFile(path)` | 存在则删除 |

### YCSimpleDownloadUtil

| 方法 | 说明 |
|------|------|
| `downloadFile(url, savePath, successCallback, failureCallback)` | 下载文件 |
| `getErrorMessageInfo()` | 错误码映射 |

### YCSnapshotUtil

| 方法 | 说明 |
|------|------|
| `get(id)` | 已加载组件截图（组件 id） |
| `createFromBuilder(builder)` | 后台渲染 CustomBuilder 截图 |
| `snapshot(windowClass?)` | 窗口截图 |

### YCScanUtil

| 方法 | 说明 |
|------|------|
| `startScanForResult(options?)` | 默认界面扫码 |
| `generateBarcode(content, options?)` | 生成码图 PixelMap |
| `onPickerScanForResult(options?)` | 相册选图识码 |
| `onDetectBarCode(uri, options?)` | 图片识码 |
| `canIUseScan()` | 是否支持扫码 |

### YCPasteboardUtil

| 方法 | 说明 |
|------|------|
| `setDataText` / `setDataHtml` / `setDataUri` | 写入剪贴板 |
| `getData()` / `getDataStr()` / `getDataSyncStr()` | 读取 |
| `clearData()` | 清空 |
| `hasData()` / `hasDataSync()` | 是否有内容 |

### YCAssetStore

| 方法 | 说明 |
|------|------|
| `set(key, value)` / `get(key)` / `has(key)` / `remove(key)` | 关键资产 CRUD |
| `setAssetMap` / `getAssetMap` / `updateAssetMap` / `removeAssetMap` | 批量操作 |

### YCNetworkUtil

| 方法 | 说明 |
|------|------|
| `init()` | 初始化 |
| `getInstance()` | 单例 |
| `isConnected()` | 是否有网络 |
| `hasDefaultNet()` / `hasDefaultNetSync()` | 默认网络是否激活 |
| `hasNetWiFi()` | 是否 Wi-Fi |
| `getNetBearType()` | 网络承载类型 |
| `getIpAddress()` | IP |
| `register(listener)` / `unregister(listener)` | 网络状态监听 |

枚举 `NetworkType`：`NET_TYPE_UNKNOWN` | `NET_TYPE_LOST` | `NET_TYPE_WIFI` | `NET_TYPE_MOBILE` | `NET_TYPE_ETHERNET` | `NET_TYPE_VPN`

`NetworkListener` 支持链式设置：`netAvailableCallback` / `netLostCallback` / `netCapabilitiesChangeCallback` 等。

### YCConnectionUtil

| 方法 | 说明 |
|------|------|
| `getNetBearType()` | ConnectionType 枚举 |
| `getNetBearerType()` | 承载类型 string |
| `getOperatorName()` | 运营商 |
| `getDefaultSlotId()` | 默认卡槽 |
| `getNetTypeSync()` / `getNetType(callback)` | 网络类型 |

枚举 `ConnectionType`：`NONE` | `WIFI` | `CELLULAR` | `ETHERNET`

### YCDeviceUtil

| 方法 | 说明 |
|------|------|
| `getDeviceId()` | 设备 ID |
| `isPad()` | 是否平板 |
| `getDeviceType()` / `getDeviceTypeStr()` | 设备类型 |
| `getScreenDensity()` | 屏幕密度 |
| `getDirection()` | 屏幕方向 |
| `getConfiguration()` / `getConfigurationSync()` | 设备配置 |
| `getDeviceCapability()` / `getDeviceCapabilitySync()` | 设备能力 |
| `startVibration()` / `stopVibration()` | 振动 |

### YCDisplayUtil

| 方法 | 说明 |
|------|------|
| `getDefaultDisplaySync()` | 默认 display |
| `getWidth()` / `getHeight()` | 屏幕宽高 px |
| `getOrientation()` / `getDisplayState()` | 方向与状态 |
| `getCutoutRect()` / `getCutoutHeight()` | 刘海/挖孔区域 |
| `isFoldable()` / `getFoldStatus()` / `getFoldDisplayMode()` | 折叠屏 |
| `onFoldStatusChange(cb)` / `offFoldStatusChange(cb)` | 折叠状态监听 |

### YCAppInfoUtil

| 方法 | 说明 |
|------|------|
| `updateContext(context)` / `updateWindowStage(windowStage)` | 初始化（Ability 中调用） |
| `getContext()` / `getUIContext()` | 上下文 |
| `getMainWindow()` | 主窗口 |
| `returnHome()` | 回桌面不杀进程 |
| `setWindowBrightness` / `setWindowKeepScreenOn` / `setWindowPrivacyMode` | 窗口属性 |
| `setWindowBackgroundColor` / `setWindowFocusable` / `setWindowTouchable` | 窗口属性 |
| `toAppSetting()` / `toNetworkSetting()` / `toNotificationSetting()` | 跳转系统设置 |
| `getBrand()` / `getPhoneModel()` / `getDeviceType()` / `getSystemVersion()` | 设备信息 |
| `getAppName()` / `getAppVersion()` / `getAppVersionCode()` / `getBuildVersion()` | 应用信息 |
| `getAppBoundleName()` / `getAppIdentifier()` / `getAppSignatureInfo()` | Bundle 信息 |
| `getIPAddress()` | IP 地址 |

### YCAppEnvironmentUtil

| 方法 | 说明 |
|------|------|
| `getInstance()` | 单例 |
| `updateEnvironment(buildType, netEnv)` | 更新环境 |
| `isDebugMode()` | 是否调试 |
| `getEnvironment()` | NetEnvironment |
| `getBuildType()` | BuildType |

枚举 `BuildType`：`DEBUG` | `STAGING` | `ONLINE_TEST` | `RELEASE`  
枚举 `NetEnvironment`：`LOCAL` | `STAGING` | `RELEASE`

### YCPermissionManager（导出常量，YCPermissionHelper 单例）

| 方法 | 说明 |
|------|------|
| `requestPermission(permission, callback)` | 申请权限 |
| `checkPermission(permission)` | 检查权限 |
| `openApplicationSetting()` | 打开应用设置 |

### YCCheckInstalled

| 方法 | 说明 |
|------|------|
| `isWXAppInstalled()` | 是否安装微信 |
| `isAliPayAppInstalled()` | 是否安装支付宝 |
| `checkAppInstalled(bundleName)` | 检查指定应用 |

### YCBreakpointSystem

| 方法 | 说明 |
|------|------|
| `getInstance()` | 单例 |
| `getCurrentBreakpoint()` | 当前断点 sm/md/lg |
| `register()` / `unregister()` | 注册/取消 mediaQuery 监听 |
| `addBreakpointListenerList(listener)` / `removeBreakpointListenerList(listener)` | 监听器 |

接口 `BreakpointListener.onBreakpointChange(breakpoint)`

### YCOrationChangeUtil

| 方法 | 说明 |
|------|------|
| `getInstance()` | 单例 |
| `register()` / `unRegister()` | 注册方向变化 |
| `addOrientationListener(cb)` / `removeOrientationListener(cb)` | 监听器 |
| `showStatusBarLandscape(show)` | 横屏状态栏显隐 |

### YCFormatter

| 方法 | 说明 |
|------|------|
| `formatFileSize(byteLength)` | 字节 → 可读大小 |

### YCFontManager

| 方法 | 说明 |
|------|------|
| `registerFont(type: YCFontType)` | 注册字体 |

枚举 `YCFontType`：`ALIBABA_PUHUI_TI_HEAVY` | `ALIBABA_PUHUI_TI_BLACK`

### YCMediaPool

| 方法 | 说明 |
|------|------|
| `init()` | 初始化 SoundPool |
| `playRawMedia(rawFile)` | 播放 raw 音频 |
| `release()` | 释放 |
| `setOffCallback()` | 关闭监听 |

---

## UI 能力

### YCScreenUtils

| 方法 | 说明 |
|------|------|
| `addPageOrientation(routerName, orientation)` | 页面默认方向 |
| `getPageOrientation(routerName)` | 获取页面方向 |
| `setWindowLayoutFullScreen(isFull)` | 全屏布局 |
| `setPreferredOrientation(orientation, onSuccess?)` | 设置方向 |
| `getPreferredOrientation()` | 当前方向 |
| `currentScreenIsPortrait()` | 是否竖屏 |
| `getScreenWidth()` / `getScreenWidthVp()` | 屏宽 |
| `getScreenHeight()` / `getScreenHeightVp()` | 屏高 |
| `getPortraitWidthVp()` / `getPortraitHeightVp()` | 竖屏尺寸 |
| `getLandscapeWidthVp()` / `getLandscapeHeightVp()` | 横屏尺寸 |
| `getScreenSafeRect()` / `getCacheRect()` | 安全区域 SafeRect |
| `isShowNavigation()` | 是否显示导航栏 |
| `isFoldable()` / `getFoldStatus()` / `onFoldStatusChange()` | 折叠屏（部分与 YCDisplayUtil 重叠） |

类 `SafeRect`：属性 `top` / `left` / `bottom` / `right`

### YCStatusBarUtil

| 方法 | 说明 |
|------|------|
| `getStatusBarHeight()` / `getStatusBarHeightVp()` | 状态栏高度 |
| `statusBarColor(color)` | 背景色 |
| `statusBarContentColor(color)` | 内容色 |
| `statusBarVisibility(visibility)` | 显隐 |

### YCNavigationBarUtil

| 方法 | 说明 |
|------|------|
| `getNavigationBarHeight()` / `getNavigationBarHeightVp()` | 导航栏高度 |

### YCKeyBoardUtil

| 方法 | 说明 |
|------|------|
| `getKeyBoardHeight()` / `getKeyBoardHeightVP()` | 键盘高度 |
| `showSoftKeyboard()` / `hideSoftKeyboard()` | 显隐键盘 |

### YCWindowManager

| 方法 | 说明 |
|------|------|
| `init(windowStage)` | 初始化 |
| `getWindowStage()` | 获取窗口 |
| `createWindow(options)` | 创建子窗口 |
| `setWindowBackgroundColor()` | 子窗口背景透明 |
| `closeWindow()` | 关闭 |
| `updateHeight()` / `updateWidth()` | 更新尺寸 |

### YCImageUtil

| 方法 | 说明 |
|------|------|
| `convertPixelMap(...)` | 资源图 → PixelMap |

### ObservedArray\<T\>

继承 `Array<T>`，配合 `@Observed` 用于 UI 数据变更监听。

---

## 系统能力

### getAppInfo / getAppInfoAsync

| 函数/类 | 说明 |
|---------|------|
| `AppInfo` | bundleName / versionName / versionCode |
| `getAppInfo()` | 同步获取应用信息 |
| `getAppInfoAsync(block)` | 异步获取 |

### YCPhoneUtil

| 方法 | 说明 |
|------|------|
| `jump2tell(phoneNumber)` | 跳转拨号页 |

### YCMediaUtil

| 方法 | 说明 |
|------|------|
| `setAVPlayerCallback(...)` | 注册回调 |
| `playUrl(url)` | 在线播放 |
| `playPath(path)` | 沙盒文件播放 |
| `createPlayer()` | 创建 AVPlayer |
| `avPlayerFdSrcDemo(...)` | 播放资源文件 |

### YCProcessLifecycleManager

| 方法 | 说明 |
|------|------|
| `onForeground()` / `onBackground()` | 分发前后台事件 |

### YCProcessLifecycleOwner

| 方法 | 说明 |
|------|------|
| `get()` | 单例 |
| `addObserver(observer)` / `removeObserver(observer)` | 观察者 |

接口 `YCLifecycleObserver`：`onForeground()` / `onBackground()`

---

## 路由

### YCRouterPlugin

页面占位装饰器：`YCRouterPlugin(param)` → 返回 Object；从 `@yangcong/utils` 导入。  
hvigor 模块编译插件用 `@guanghe-pub/hmrouter-plugin` 的 `YCRouterPlugin('har')`（与 utils 中占位不是同一产物，详见 hm-yc-router）。
