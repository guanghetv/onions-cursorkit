---
name: add-h5-bridge-enhancement
description: >-
  Adds a new H5 Riki bridge enhancement for WKWebView: implement a class method on
  one of the RBusiness_* modules and register the method name in YCNewBridgeMap.json.
  Use when the user mentions H5 增强、JSBridge、Riki 增强、YCNewBridgeMap、RBusiness、
  RFuncRelay、H5 调原生、browser bridge, or adding a new bridge API for WebView.
---

# 新增 H5（Riki）业务增强

## 背景

洋葱数学 iOS 中，H5 通过 **Riki** 桥调用原生。映射表 `YCNewBridgeMap.json` 决定某个**增强方法名**由哪个**模块类**处理；业务侧自定义能力写在 `RBusiness_*` 系列类里，并在启动时通过 `RFuncRelay addPrioritySearchClass` 优先从这些类里解析方法。

仅出现在映射表内的增强会走 Riki 新链路；未配置的仍走旧链路（见业务代码里对映射表的注释）。

## 涉及路径

| 用途 | 路径 |
|------|------|
| 业务增强实现（Objective-C） | `YCMath-iOS/Utils/RikiBusinessHandler/Business/RBusiness/` |
| 方法名 → 模块类 映射 | `YCMath-iOS/Utils/RikiBusinessHandler/YCNewBridgeMap/YCNewBridgeMap.json` |
| 注册 RBusiness 类到 Riki | `YCMath-iOS/AppDelegate/AppDelegateManager.m` → `configBussinessRikiClass`（已有五个类，**新增方法一般不必改这里**） |

## RBusiness 文件与职责（共 5 个）

按职责把新方法加到**其中一个** `.m` 即可（配套 `.h` 通常保持空接口，方法不必声明到头文件——运行时按 selector 分发）：

| 文件 | 典型职责 |
|------|----------|
| `RBusiness_Browser.m` | WebView/浏览器 UI、导航、与页面展示相关 |
| `RBusiness_Database.m` | 本地存储、偏好、文件落盘等 |
| `RBusiness_Media.m` | 音视频、下载、播放相关 |
| `RBusiness_System.m` | 系统能力：设备、权限、剪贴板、打开 App 等 |
| `RBusiness_AppService.m` | 应用业务：登录态、Tab、弹窗、与产品流程强相关 |

若不确定归类，优先与现有同类增强放在同一文件（在 `YCNewBridgeMap.json` 里搜相近 key 的 value）。

## 映射表约定（YCNewBridgeMap.json）

- **Key**：H5/JS 侧调用的**增强方法名**（与原生 selector 的方法名部分一致，见下）。
- **Value**：
  - 基座 Pod 内建模块：短名如 `RSystem`、`RBrowser`、`RMedia`、`RAppService`、`RDatabase`、`RLifeCycle`。
  - **本仓库业务自定义增强**：必须使用**完整类名**字符串，例如 `RBusiness_AppService`、`RBusiness_Media`（与 `RBusiness_*.m` 的 `@implementation` 名一致）。

新增业务增强时，在 JSON 中增加一行，例如：

```json
"yourNewBridgeMethod": "RBusiness_AppService"
```

保持 JSON 合法：注意逗号、引号；不要重复 key。

## 方法签名（必须一致）

在选定的 `RBusiness_*.m` 中增加 **类方法**，签名为：

```objc
+ (void)yourNewBridgeMethod:(id)data
                     success:(SuccessBlock)success
                     failure:(FailureBlock)failure
```

- `data`：H5 传入参数，常见为 `NSDictionary`，需做类型校验。
- 成功：`success(...)` 传入 H5 需要的返回值（按现有桥约定，可能是字典、布尔等）。
- 失败：`failure(...)` 传入错误信息（字符串或约定类型），与项目内其他增强保持一致。

参考现有实现，例如 `RBusiness_Browser.m` 中的 `redirectURL:success:failure:`、`RBusiness_AppService.m` 中的 `getAppCurrentTab:success:failure:`。

## 操作清单（给 Agent / 开发者）

0. **输出差异清单**；**先打开样板间** `ycmath-ios-dev-assistant/references/samples/h5-bridge-rbusiness/`（snippet + Map 条目）。
1. **定类**：根据职责选定 `RBusiness_Browser` / `RBusiness_Database` / `RBusiness_Media` / `RBusiness_System` / `RBusiness_AppService` 之一。
2. **实现**：把样板方法粘进对应 `.m`，改方法名与返回字段；做好 `data` 校验（与邻近方法一致）。
3. **注册映射**：按样板 `YCNewBridgeMap.entry.json` 合并进正式 JSON，`"方法名": "RBusiness_XXX"`（全名）。
4. **H5**：使用同一方法名调用桥。
5. **验证**：含该 WebView 的页面走查；确认映射表已打进 bundle。

## 常见遗漏

- JSON 的 value 写成了短名 `RMedia` 但实现写在 `RBusiness_Media`：业务增强应写 **`RBusiness_Media`** 等全名。
- 方法名与 JSON key 不一致（大小写、拼写）。
- 未校验 `data` 类型导致崩溃。
- 修改 JSON 后未重新编译/安装，旧包仍用旧映射表。

## 与「四个文件」说法的关系

仓库内业务增强落地文件为 **五个** `RBusiness_*.m`（含 `AppService`）。若团队口语中说「四个」，一般是指 Browser / Database / Media / System 四类基础划分；**以实际五个文件为准**，App 级业务多数在 `RBusiness_AppService.m`。
