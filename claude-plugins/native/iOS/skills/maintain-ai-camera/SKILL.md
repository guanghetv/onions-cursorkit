---
name: maintain-ai-camera
description: >-
  Maintains the AI camera feature under YCMath-iOS/VC/YCAICamera: routing,
  YCAICameraVC/VM, embedded H5 container (YCAICarmeraWebViewVC), lifecycle
  handlers, image pipeline, CMD, and analytics. Use when the user mentions
  AI 相机、YCAICamera、aicamera、openAiCamera、openAiCameraForResult、browserAiCamera、题框、拍照搜题、
  questionBox、曲面矫正、YCAICarmeraWebViewVC、openAiCamera 入参、jumpUrl、levelFirst、
  sceneType、imageProcess、compressTargetSize、type 5、cropForResult, or edits files under VC/YCAICamera.
---

# 维护 AI 相机业务（YCAICamera）

## 代码根目录

```
YCMath-iOS/VC/YCAICamera/
├── VC/           YCAICameraVC（主流程）、YCAICarmeraWebViewVC（H5 容器单例）
├── VM/           YCAICameraVM（路由入参解析、菜单配置、业务状态）
├── Model/        YCAICameraConfigModel（一级/二级菜单、示例图配置）
├── View/         预览、底部栏、菜单、裁剪/网格/引导等子视图；内含 JXPageControl
├── Utils/        常量、方向、相册、增强、埋点封装
└── CMD/          题框等网络请求（如 YCAICameraQuestionBoxCMD）及本地示例 JSON
```

改动前先定位：**纯 UI** 多在 `View/`；**入参与配置** 在 `VM` + `Model`；**与 H5 协同** 看 `YCAICarmeraWebViewVC` + `YCAICameraVC` 里通知与 `show(data:)`。

## 入口与路由

- **URL**：`ycmath://yangcong345.com/aicamera`（`RBusiness_System` 的 `openAiCamera` 在权限通过后 `routeURL` 并传入 `data` 字典）。
- **路由类**：`YCAICameraVC`，`routePattern()` 为 `"aicamera"`，通过 `SwiftyLoad.registerRouterClass` 注册。
- **初始化**：`init(routeParameters:)` 内调用 `viewModel.configData(data: parameters)`；校验失败则 `isDataCorrect == false`，`viewDidLoad` 会 Toast「数据不合法」并 `pop`。

新增或修改**从 H5/路由带进相机的参数**时，同步改 `YCAICameraVM.configData` 及文档，避免只改一端。

## H5 增强 `openAiCamera` 入参约定

H5 调用增强 `openAiCamera` 时传入的 **字典** 即路由 `parameters`，由 `YCAICameraVM.configData` 解析。以下为产品侧字段说明（JSON 须合法，勿使用中文逗号 `，`）。

### 根字段

| 字段 | 类型 | 说明 | iOS 默认（`configData` 未传时） |
|------|------|------|-------------------------------|
| `jumpUrl` | String | 结果页 H5 地址（可带 query），用于预加载 Web 容器 | `""` |
| `defaultSceneType` | String | 默认选中的场景，与某个二级菜单的 `sceneType` 一致；可为空 | `""`；若本地偏好 `lastSelectSceneType` 有值会覆盖 |
| `scaleMinSize` | Int | 压缩时**短边**像素，长边等比；越大越清晰，处理越慢 | 手机 `680`，Pad `720` |
| `compressTargetSize` | Int | 目标体积上限，**KB** | `100`（与安卓默认 300KB 不同，以协议为准） |
| `levelFirst` | Array | 一级菜单列表；**为空则 `configData` 返回 false**，页面退出 | 必填 |

### `levelFirst[]`（一级菜单）

| 字段 | 类型 | 说明 |
|------|------|------|
| `name` | String | 一级 Tab 名称 |
| `levelSecond` | Array | 二级菜单列表 |

### `levelSecond[]`（二级菜单，映射 `YCAISecondMenu`）

| 字段 | 类型 | 说明 |
|------|------|------|
| `name` | String | 菜单名称 |
| `content` | String | 取景页展示文案（换行可用 `\n`） |
| `teacherHeader` | String | 快门/确认等按钮上的头像 URL |
| `sceneType` | String | 场景标识，用于默认选中与埋点；须与 `defaultSceneType` 或本地记录一致才能命中。产品约定示例：`singleProblem`（拍单题）、`multiProblem`（拍多题/整页）、`topic`（拍知识点） |
| `loadingHeader` | String | Loading 头像 |
| `loadingTip` | String | Loading 文案 |
| `clipTip` | String | 裁剪确认态底部提示（如单题裁剪） |
| `type` | Int | 相机 UI/功能样式：`1` 单题、`2` 整页、`3` 单题裁剪（复习大师）、`4` 跨页题、`5` **框选裁剪 ForResult**（取景/拍后对齐单题；经 `openAiCameraForResult` 回传沙盒路径）。仅未知值才回落 `1` |
| `showExample` | Bool | 首次是否展示示例入口 |
| `needExampleProcess` | Bool | 是否走示例流程 |
| `imageProcess` | [String] | 拍完后**原生接口处理链**；**空数组或不传则不调接口**，直接回传图片给 H5。可选值见下表 |
| `eventData` | Object | 埋点扩展字段，随 `YCAICameraDataTracker` 上报 |
| `example` | Object? | 为 null/省略则无示例入口；含 `imgUrl[]`、`describe`、`tips` |
| `iscorrection` | Bool | 是否关闭矫正（模型字段，默认 false） |
| `needAnalysis` | Bool | 协议中「是否需要解析」；**当前 `YCAISecondMenu` 未定义该属性，原生未消费**；若产品依赖需在 Model + 业务链补全 |

### `imageProcess` 取值

| 常量 | 含义 |
|------|------|
| `IMAGE_PROCESS_MODE_CURVE_CORRECTION` | 曲面矫正 |
| `IMAGE_PROCESS_MODE_ROTATION` | 旋转摆正 |
| `IMAGE_PROCESS_MODE_QUESTION_BOX` | 框题（走题框等接口能力） |

### 最小合法结构示例

```json
{
  "jumpUrl": "https://example.com/result?page=1",
  "defaultSceneType": "singleProblem",
  "scaleMinSize": 680,
  "compressTargetSize": 100,
  "levelFirst": [
    {
      "name": "拍题",
      "levelSecond": [
        {
          "name": "拍单题",
          "content": "平行纸面拍照\\n题目放入框内识别更准",
          "teacherHeader": "https://fp.yangcong345.com/middle/1.0.0/ai_camera_normalheader.png",
          "sceneType": "singleProblem",
          "loadingHeader": "https://fp.yangcong345.com/middle/1.0.0/ai_camera_loading.png",
          "loadingTip": "让我仔细看看图片上的内容…",
          "clipTip": "只选一道题，解析更精准哦~",
          "type": 1,
          "showExample": true,
          "needExampleProcess": false,
          "imageProcess": ["IMAGE_PROCESS_MODE_CURVE_CORRECTION"],
          "eventData": {},
          "example": {
            "imgUrl": ["https://…/a.png", "https://…/b.png"],
            "describe": "对齐手机/平板平行于纸面\\n把内容摆正铺平",
            "tips": "点我体验一下拍照页学习流程！"
          }
        }
      ]
    }
  ]
}
```

### 与原生解析的对应关系

- 根字段解析见 `YCAICameraVM.configData`：`jumpUrl`、`defaultSceneType`、`compressTargetSize`、`scaleMinSize`、`levelFirst` → `kj.modelArray(YCAIFirstMenu.self)`。
- 二级菜单字段以 **`YCAICameraConfigModel.swift`** 中 `YCAISecondMenu` 为准；H5 多传字段一般被忽略，**少传则用模型默认值**（空字符串 / false / 空数组）。

## 原生相机层（简要）

- **`YCAICameraMainView`**：`AVCaptureSession` 拍照/帧、手电筒、与 `YCAICameraVM` 联动；模式切换 `YCAICameraFunctionType`（单题/整页/裁剪等）。
- **`YCAICameraBottomView`**：快门、相册、重拍等交互状态（`YCAICameraCaptureType`）。
- **图片处理开关**：`YCAISecondMenu.imageProcess` 字符串与 `YCAICameraDefine` 中 `YCAICameraImageProcessType` 对应（如 `IMAGE_PROCESS_MODE_QUESTION_BOX`、`IMAGE_PROCESS_MODE_ROTATION`）。
- **工具类**：`YCImageEnhancer`、`YCAIGetLatestPhoto`、`YCAIOrientationDetector` 等；横竖屏与 `PortraitScreenWidth/Height` 等与 `YCPlatformScreen` 配合。

## H5 容器与生命周期（重点）

单例 **`YCAICarmeraWebViewVC`**（文件名拼写为 **Carmera**，全局搜索时注意）：

- `loadContainer(url:injectData:)`：创建 `YCOneBrowserViewController`，解析 URL 中 `orientation`（`horizontal` / 其他为竖屏）写入 `YCOneBrowserConfiguration`。
- 在 `r_service` 上 **registerHandler** 的名称需与 H5 约定一致：
  - `browserAiCameraReady` → 置 `isReady = true`，发通知 `browserAiCameraReady`
  - `browserAiCameraResume` → 通知 `browserAiCameraResume`
  - `browserAiCameraClose` → 通知 `browserAiCameraClose`
- **`show(data:)`**：向 Web 发事件 `browserAiCameraShow`（`sendEvent`）。

`YCAICameraVC` 在预加载 Web 容器后 **监听上述通知**，在 `browserAiCameraReady` 等 selector 里处理展示与数据回传。**不要改通知名或 handler 名** 除非同步改 H5 与 `YCNewBridgeMap.json` 中对应增强（映射表里这些 key 指向 `RLifeCycle`，实际处理在 WebView 插件侧 + 本处 registerHandler）。

## 网络与题框

- **`YCAICameraQuestionBoxCMD`**：`study-ai-agent/visual-search/questionBox`，POST，`imageBase64`、`distortionCorrection`、`imageUrl`（可选）；超时 8s。
- 新增同类接口：优先沿用 `YCMathRequest` 子类模式，放在 `CMD/` 或按项目惯例与相机模块放一起。

## 埋点

统一走 **`YCAICameraDataTracker`**（`YCPlatformDataTrack`，`category: "camera"`）：

- `enterCameraPhotographPage` / `enterCameraSingleProblemSelectPage` / `clickCameraPhotographPageButton` / `leaveCameraPhotographPage`

新增关键步骤时补事件，并保持 `eventValue` 与现有字段（如 `button`、`duration`）风格一致。

## 本地调试配置

- **`CMD/aicamera_exam.json`**：`YCAICameraVM.getConfigData()` 读取，用于本地模拟；**线上以路由传入字典为准**（`getConfigData` 在 `configData` 里默认注释掉）。
- JSON 字段需与 **`YCAIFirstMenu` / `YCAISecondMenu`**（KakaJSON `Convertible`）对齐；示例文件里若出现历史错拼（如 `congtent`），以模型属性 **`content`** 为准，避免无效字段。

## 与 H5 增强 skill 的关系

- **打开相机**：`openAiCamera` → `RBusiness_System`（权限、模拟器分支；出口仍走 `jumpUrl` Web）。
- **打开相机并回传本地图**：`openAiCameraForResult` → `RBusiness_System`（挂起桥回调；确认裁剪后 `success({ imagePath })`，取消 `failure({ state: cancel })`）。会话见 `YCAICameraForResultSession`（**不依赖**入参 `forResult` 字段）。**不**预加载 / 跳转 `jumpUrl` Web。
- **仅查权限**：`browserGetCameraAuthorizationStatus`（同 `RBusiness_System`）。
- **改桥接名 / 映射**：见项目 skill **`add-h5-bridge-enhancement`**（`YCNewBridgeMap.json` + `RBusiness_*`）。

### `openAiCameraForResult` 约定

- 入参结构与 `openAiCamera` 相同（`levelFirst` 等由**前端组装**，原生只 `configData` 解析）。
- 典型：`needExampleProcess: false`，二级菜单 `type: 5`（`cropForResult`）。
- 成功：`{ "imagePath": "<沙盒绝对路径>" }`；取消/返回：`{ "state": "cancel" }`。
- 二次调用会先 cancel 旧会话再开新会话。

## 修改清单（自检）

- [ ] 路由参数、`configData` 解析、模型字段一致  
- [ ] H5 handler / 通知名与 Web 页、映射表一致  
- [ ] 相机权限、会话启停（`viewWillAppear` / `viewDidDisappear`）未破坏  
- [ ] 新接口 / 新埋点已补 CMD 与 `YCAICameraDataTracker`（若需要）  
- [ ] 使用 **Swift 5** 语法；新增 UI 时按需调用 MCP **ycmath** `get_ycmath_project_rules`、**switchui** `get_switchui_document`（本模块以 UIKit 为主）

## 常见坑

- **`YCAICarmeraWebViewVC`** 类名与文件名拼写（Carmera）在工程内已固定，全局替换需谨慎。  
- **`isReady`** 为 false 时逻辑会等待 Web 就绪；排查 H5 是否调用 `browserAiCameraReady`。  
- **权限**与 **模拟器**：`openAiCamera` 对模拟器直接进路由，真机走 `AVAuthorizationStatus`；行为不一致时先区分环境。
