# H5 / Riki 业务增强样板间

> 不要新建第 6 个 `RBusiness` 类。把方法**粘进**现有五个之一，并注册映射表。

## 文件

| 文件 | 用法 |
|------|------|
| `RBusiness_FeatureDemo.m.snippet` | 复制方法体到目标 `RBusiness_*.m` |
| `YCNewBridgeMap.entry.json` | 把 key/value **合并**进正式 `YCNewBridgeMap.json` |

工程路径：

- `YCMath-iOS/Utils/RikiBusinessHandler/Business/RBusiness/`
- `YCMath-iOS/Utils/RikiBusinessHandler/YCNewBridgeMap/YCNewBridgeMap.json`

## 选类（定落点）

| 类 | 典型职责 |
|----|----------|
| `RBusiness_Browser` | WebView / 导航 / 页面展示 |
| `RBusiness_Database` | 本地存储 / 偏好 |
| `RBusiness_Media` | 音视频 / 下载 |
| `RBusiness_System` | 设备 / 权限 / 系统能力 |
| `RBusiness_AppService` | 登录态 / Tab / 强业务 |

## 只改这些

| 位置 | 改什么 |
|------|--------|
| 方法名 | `featureDemoBridgeMethod` → 与 H5 约定一致 |
| 落点类 | snippet 里的 `@implementation` / JSON value |
| `data` 校验与返回字典 | 业务字段 |
| JSON key | 与方法名（冒号前）完全一致 |

## 不要改

- 签名形状：`+ (void)name:(id)data success:failure:`
- 业务增强 JSON value 写成短名 `RSystem`（应写 `RBusiness_System`）
- 一般**不必**改 `AppDelegateManager` 的 `configBussinessRikiClass`

## 对照

`add-h5-bridge-enhancement` skill；同文件现有方法如 `openAiCamera:`、`redirectURL:`。
