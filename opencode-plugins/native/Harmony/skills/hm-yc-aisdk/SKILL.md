---
name: hm-yc-aisdk
description: >-
  HarmonyOS 项目 @yangcong/aisdk AI 能力 SDK 使用指南。涉及图像处理（框题/旋转/正畸）、姿态/视距检测、语音转写、H5 AI Bridge 时，必须先查本 skill，禁止自建等价 AI 客户端封装。Use when implementing imageProcess, skeleton detection, ASR, or AIClient in HarmonyOS/ArkTS code.
---

# YC AI SDK

> 包名：`@yangcong/aisdk`  
> 导入：`import { YCAIClientManager, AIData, YCProcessType, AIClient } from '@yangcong/aisdk'`

## 强制规则

1. **统一创建**：`YCAIClientManager.createClient(aiData)`，回调里处理 `AIResponse`；生命周期结束调用 `client.stop()` / `client.destroy()`。
2. **adapters 决定能力**：`aiData.adapters` 填 `YCProcessType` 常量（见下表）；`createClient` 目前挂载 image / 实时 ASR / 文件 ASR / 姿态，**不含** `textToAudio`（TTS 类在 SDK 内未接入 Manager）。
3. **禁止深路径**：只从 `@yangcong/aisdk` 导入；勿写 `src/main/ets/...`。
4. **勿与播放器 AI 问答混淆**：`YCAIQA*`、`YCAIWebResultModel` 等为业务模块，非本 SDK。
5. **权限与 Context**：姿态检测需相机权限（SDK 内会 `requestPermission`）；文件 ASR / 上传链路需 `YCAppInfoUtil.getContext()`（hm-yc-utils）。

## adapters（YCProcessType）

| 常量 | 值 | 能力 | 项目用法 |
|------|-----|------|----------|
| `TYPE_IMG` | `imageProcess` | 图片 URL 正畸/旋转/框题 | `PixelMapHelper.processPixelMap`（camera） |
| `TYPE_FACE` | `face` | 骨架/视距检测（相机流） | `DistanceProtectPlugin`（player 护眼） |
| `TYPE_ASR` | `realAudioToText` | 实时麦克风转写 | H5 Bridge `AITask` |
| `TYPE_ASR_VIDEO` | `audioFileToText` | 音频文件转写 | H5 / 示例 |
| `TYPE_TTS` | `textToAudio` | 文字转语音 | **未接入** `createClient`，勿在 adapters 中使用 |

## 核心 API

| API | 说明 |
|-----|------|
| `YCAIClientManager.createClient(data: AIData)` | 按 `adapters` 组装处理器链，返回 `AIClient` |
| `YCAIClientManager.isEnable(type)` | 能力是否可用（Bridge `AITaskAvailable`） |
| `client.execute(callback, partialRequest?)` | 执行；`AIResponse.success` / `data` / `error` |
| `client.getProcess(YCProcessType)` | 取具体 Process（如 `SkeletonDetectionProcess`） |
| `client.stop()` / `client.destroy()` | 停止 / 释放（护眼插件销毁时必调） |

```typescript
let aiData: AIData = {
  taskNumber: '',           // Bridge 场景用唯一 taskNumber 复用 client
  data: { /* 见各能力请求体 */ },
  adapters: [YCProcessType.TYPE_IMG],
}

let client = YCAIClientManager.createClient(aiData)
client.execute((res: AIResponse) => {
  if (!res.success) { return }
  // res.data 类型随 adapter 变化
})
```

## 项目惯例

### 图像处理（camera）

搜 `PixelMapHelper`：先上传得 `url`，再：

```typescript
let request: ImageRequest = { url, modes: ['IMAGE_PROCESS_MODE_QUESTION_BOX', ...] }
let aiData: AIData = { taskNumber: '', data: request, adapters: [YCProcessType.TYPE_IMG] }
YCAIClientManager.createClient(aiData).execute((res) => {
  let resp = res.data as PixelMapResponse  // imageUrl + questionBoxResult(Result/DataItem)
})
```

框选 UI 使用 `DataItem.itemPositionShow`（`ImageSelectView`）。

### 视距/姿态检测（player）

搜 `DistanceProtectPlugin`：

```typescript
let aiData: AIData = {
  taskNumber: '',
  adapters: [YCProcessType.TYPE_FACE],
  data: { timer: 3000 } as SkeletonDetectionRequest,
}
this.client = YCAIClientManager.createClient(aiData)
this.faceProcess = this.client.getProcess(YCProcessType.TYPE_FACE) as SkeletonDetectionProcess

this.client.execute((result) => {
  let data = result.data as SkeletonDetectionResponse  // tooClose / pose
})
// 暂停检测：this.faceProcess?.pause()；调频率：setCheckTime(ms)
// 结束：this.client?.destroy()
```

### H5 Bridge（home）

`YCAIModule` 在 `RikiTask` 注册；事件名：

| 事件 | 说明 |
|------|------|
| `AITaskAvailable` | 入参 `adapter`，返回 `isEnabled` |
| `AITask` | 入参 `AIData`，执行并回传 `data` / `error` |
| `AITaskStop` | 入参含 `taskNumber`，`client.stop()` |
| `AITaskDestroy` | 销毁并移除缓存 client |

搜 `YCAIBridge` / `YCAIModule`，业务侧勿重复造 Bridge。

### 音频文件 ASR

```typescript
import { SpeechToTextRequest, SpeechToTextResponse } from '@yangcong/aisdk'

let data: SpeechToTextRequest = {
  mediaData: '',
  audioFormat: 'pcm',  // pcm / wav / mp3 等
  localPath: YCAppInfoUtil.getContext().cacheDir + '/audio.pcm',
}
let aiData: AIData = { taskNumber: '', data, adapters: [YCProcessType.TYPE_ASR_VIDEO] }
```

## Index 导出

| 导出 | 说明 |
|------|------|
| `YCAIClientManager` / `AIClient` / `Builder` | 客户端创建与低级组装 |
| `AIData` / `AIRequest` / `AIResponse` / `Process` | 请求响应模型 |
| `YCProcessType` / `LoadState` | 能力与加载状态 |
| `ImageRequest` / `PixelMapResponse` / `Result` / `DataItem` | 图像处理 |
| `SkeletonDetectionResponse` / `SkeletonDetectionProcess` | 姿态检测 |
| `SpeechToTextRequest` / `SpeechToTextResponse` | 语音转写 |
| `ImageProcess` | 图像 Process（`AIClient.builder` 扩展时用） |

`MainPage` 为 demo 页，业务模块勿引用。

## 与相关 skill 协作

| 场景 | 选用 |
|------|------|
| 相机权限 | `YCPermissionManager`（hm-yc-utils） |
| 缓存目录 / Context | `YCAppInfoUtil.getContext()`（hm-yc-utils） |
| 图片上传网络 | `YCNetClient`（hm-yc-network） |
| 本地配置开关 | `YCPreference`（hm-yc-preference，如视距检测开关） |
| Bridge 注册 | 搜 `YCAIModule`、`RikiTask` |
