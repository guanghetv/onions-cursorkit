---
name: hm-yc-download
description: >-
  HarmonyOS 项目 @yangcong/download 下载 SDK 使用指南。涉及视频/PDF 缓存、批量下载、断点续传、下载队列、进度监听时，必须先查本 skill，禁止自建等价 DownloadManager 或重复封装任务队列。Use when implementing file downloads, video cache, PDF cache, or download listeners in HarmonyOS/ArkTS code.
---

# YC Download 下载库

> 包名：`@yangcong/download`  
> 导入：`import { DownloadManager, DownloadConfig, DownloadResourceModel, DownloadTaskStatusType } from '@yangcong/download'`

## 强制规则

1. **统一入口**：`DownloadManager` + `DownloadConfig`；单任务用 `createDownLoadTask`，批量 URL 用 `downloadTaskWithUrls` / `addDownloadTask`。
2. **业务优先封装**：视频/PDF 离线缓存走 `cache` 模块的 `VideoDownloadHelper` / `PDFDownloadHelper`，勿在业务页直接 new 一套 Manager（搜已有 Helper）。
3. **禁止深路径**：只从 `@yangcong/download` 导入 Index 导出类型；`DownloadDataModel` / `DownloadDataTable` 未导出，扩展 DB 时搜 `VideoDownloadDbHelper` 对齐。
4. **与 hm-yc-utils 分工**：一次性简单下载（预加载、字幕等小文件）用 `YCSimpleDownloadUtil.downloadFile`（hm-yc-utils）；需队列、断点、通知、持久化时用本 SDK。
5. **目录与 Context**：`config.dirPath` 常用 `YCAppInfoUtil.getContext().filesDir + '/video'` 等绝对路径；Manager 构造时会 `mkdir`。

## 场景速查

| 需求 | 选用 |
|------|------|
| 视频离线缓存 | `VideoDownloadHelper`（cache 模块） |
| PDF 离线缓存 | `PDFDownloadHelper`（cache 模块） |
| 单次/批量 URL 下载 | `new DownloadManager(config)` + `createDownLoadTask` / `downloadTaskWithUrls` |
| 自组装 Task 再入队 | `DownloadTask.builder(url)...build()` + `DownloadManager.getInstance().startDownloadTask(task)` |
| 监听进度/状态 | `DownloadListener`；多任务 UI 用 `VideoDownloadListener`（Index 导出，带 id） |
| 暂停/恢复/取消 | `pause` / `resume` / `remove`；全局 `pauseAll` / `resumeAll` / `cancelAll` |
| 简单文件下载无队列 | `YCSimpleDownloadUtil`（hm-yc-utils） |
| H5 Bridge 下载文件 | 搜 `BrowserShareActivityCommon` |

## DownloadConfig（常用）

```typescript
let config = new DownloadConfig()
config.dirPath = YCAppInfoUtil.getContext().filesDir + '/video'  // 存盘目录
config.maxTaskCount = 2              // 最大并发
config.breakContinues = true         // 断点续传
config.showDownloadNotification = true  // true→request.agent；false→downloadFile
config.isAllowsCellularAccess = true

// 下载前解析真实 URL（视频缓存常用，见 VideoDownloadHelper）
config.realUrlRequest = (down) => Promise.resolve(true)

// 下载成功后、标记完成前处理文件（如 mp4 加密）
config.downSuccessFile = (path: string) => Promise.resolve()
```

## 常用写法

### createDownLoadTask（最常用）

```typescript
import {
  DownloadManager,
  DownloadConfig,
  DownloadResourceModel,
  DownloadTask,
  DownloadListener,
  DownloadTaskStatusType,
} from '@yangcong/download'

let config = new DownloadConfig()
config.breakContinues = true
config.dirPath = YCAppInfoUtil.getContext().filesDir + '/down'

let listener: DownloadListener = {
  success: (task: DownloadTask) => {
    let path = task.getDbData().filePath
  },
  fail: (task?: DownloadTask) => {},
  progress: (task: DownloadTask, progress: number) => {},
  stateChange: (state: DownloadTaskStatusType, task?: DownloadTask) => {},
}

let model = new DownloadResourceModel(url, fileName, '', fileDir, true, undefined, false, md5)
let manager = new DownloadManager(config)
manager.createDownLoadTask(model, listener)  // 内部自动 startDownloadTask
```

### Builder + 单例 Manager（Tab Lottie 等）

```typescript
let task = DownloadTask.builder(url)
  .setFileDir(YCAppInfoUtil.getContext().filesDir + '/lottie')
  .setFileName(name)
  .build()
task.downLoadListener = { /* DownloadListener */ }
DownloadManager.getInstance().startDownloadTask(task)
```

### 批量静态资源

```typescript
let manager = new DownloadManager(config)
manager.downloadTaskWithUrls(urlArray)
```

## DownloadTaskStatusType

| 值 | 含义 |
|----|------|
| `WAITING` | 等待 |
| `DOWNLOADING` | 下载中 |
| `COMPLETED` | 完成 |
| `FAILED` | 失败 |
| `PAUSED` | 暂停 |
| `CANCELED` / `REMOVED` | 取消 / 移除 |
| `NO_ONLINE` | 下线（知识点等业务扩展） |

## Index 导出

| 导出 | 说明 |
|------|------|
| `DownloadManager` | 任务队列、`createDownLoadTask` / `startDownloadTask` / `pause*` / `resume*` |
| `DownloadTask` | 单任务；`builder(url)`、`getDbData()`、`startDownload` / `pauseDownload` |
| `DownloadListener` / `VideoDownloadListener` | 回调（后者多 `id` 参数，mycache UI 用） |
| `DownloadConfig` | 全局/实例配置 |
| `DownloadResourceModel` | url、name、fileDir、md5 等 |
| `DownloadTaskStatusType` | 状态枚举 |
| `DownloadTaskErrorCode` | 错误码常量 |
| `DownloadDistributedRDB` | 分布式 DB 基类（cache 模块扩展表） |

## 项目惯例

**视频缓存**（`VideoDownloadHelper`）：`realUrlRequest` 拉真实播放地址；`downSuccessFile` 对 mp4 做加密；`VideoDownloadListener` 注册到 `listenerMap`。

**PDF 缓存**（`PDFDownloadHelper`）：配置类似，目录为 `filesDir + '/pdf'`。

**我的缓存 UI**（mycache）：只消费 Helper + `VideoDownloadListener`，不直接操作 SDK 队列。

**Bridge 分享下载**：临时 `new DownloadManager(config)` + `createDownLoadTask`，见 `BrowserShareActivityCommon`。

## 与相关 skill 协作

| 场景 | 选用 |
|------|------|
| 存盘路径 / Context | `YCAppInfoUtil.getContext().filesDir`（hm-yc-utils） |
| 简单下载无 DB | `YCSimpleDownloadUtil.downloadFile`（hm-yc-utils） |
| 网络请求解析真实 URL | `YCNetClient`（hm-yc-network） |
| 下载失败提示 | `YCToastManager`（hm-yc-utils） |
| 字符串判空 | `YCStringUtil.isEmpty` / `isNotEmpty`（hm-yc-utils） |
