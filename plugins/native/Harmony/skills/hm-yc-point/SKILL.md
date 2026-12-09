---
name: hm-yc-point
description: >-
  HarmonyOS 项目 @yangcong/ycpoint 埋点 SDK 使用指南。涉及事件上报、初始化、Tracer 封装、资源位埋点时，必须先查本 skill，禁止自行实现等价上报逻辑。Use when implementing analytics, event tracking, or tracers in HarmonyOS/ArkTS code.
---

# YC Point 埋点库

> 包名：`@yangcong/ycpoint`

## 强制规则

1. **统一入口**：上报只用 `YCPointManager.postPoint(category, eventKey, map?)`。
2. **优先扩展 Tracer**：先搜本仓库 `*Tracer` / `*Tracker`，有则加方法，无则新建模块级 Tracer；禁止新建通用上报工具类。
3. **init 只做一次**：App 启动层初始化（搜 `PointTask`），业务模块禁止重复 init。
4. **参数用 Map**：自定义字段 `Map<string, Object>`；公参由 `YCPointProvider` 自动附加，业务 Map 勿重复塞 userId/deviceId。
5. **勿混淆 YCPoint**：播放器里的 `YCPoint` 是坐标类，与 `@yangcong/ycpoint` 无关。

## API 一览

| 类 / 接口 | 用途 |
|-----------|------|
| `YCPointManager.init(context, isDebug, sendType, provider)` | App 启动初始化（一次） |
| `YCPointManager.postPoint(category, eventKey, map?)` | 发送埋点（业务唯一常用 API） |
| `YCPointProvider` | 公参、`getTraceUrl`、`getNowSendEventKey` |
| `YCPointSendType` | `SEND_ONION` / `SEND_THIRD` / `SEND_ALL` |
| `ComTracer.traceClickPay(...)` | 资源位点击付费（`operate` / `click_PaySceneEntrance`） |
| `YCPointBack.setInstantMode` | 调试即时发送（一般不改） |

## 常用写法

**上报（99% 场景）**：

```typescript
import { YCPointManager } from '@yangcong/ycpoint'

// 无参
YCPointManager.postPoint('setting', 'enter_SystemSettingPage')

// 有参
let map = new Map<string, Object>()
map.set('button', button)
YCPointManager.postPoint('setting', 'click_SystemSettingPage_Button', map)
```

**Tracer 封装（项目惯例）**：

```typescript
export class XxxTracer {
  private static CATEGORY = 'setting'

  static clickButton(button: string) {
    let map = new Map<string, Object>()
    map.set('button', button)
    YCPointManager.postPoint(XxxTracer.CATEGORY, 'click_xxx', map)
  }
}
```

命名：`category` 用模块域（`site`/`setting`/`download`/`homework`/`operate`）；`eventKey` 用 `enter_`/`popup_`/`click_`/`get_` 前缀。

**资源位付费**：

```typescript
import { ComTracer } from '@yangcong/ycpoint'

ComTracer.traceClickPay(scene, videoId, operateId, button, option, pageType, sectionId, taskId)
// 曝光：postPoint('operate', 'get_PaySceneEntrance', sceneMap)
```

**合并播放器公参**：

```typescript
YCPointManager.postPoint(category, eventKey, YCMapUtil.merge(map, getTrackCommonData()))
```

**初始化（仅 App 层，搜 `PointTask` 对齐）**：

```typescript
// sendType 对齐 PointTask.getSendType()：非 debug → SEND_THIRD；debug+RELEASE → SEND_ALL；其余 debug → SEND_ONION
YCPointManager.init(context, YCAppEnvironmentUtil.getInstance().isDebugMode(), sendType, provider)
```

## 场景速查

| 需求 | 选用 |
|------|------|
| 上报事件 | `YCPointManager.postPoint` |
| 多埋点同模块 | 扩展 `*Tracer` |
| 资源位点击 | `ComTracer.traceClickPay` |
| 资源位曝光 | `postPoint('operate', 'get_PaySceneEntrance', map)` |
| 合并模块公参 | `YCMapUtil.merge` + postPoint |
| App 初始化 | 搜 `PointTask`，勿在业务层 init |
