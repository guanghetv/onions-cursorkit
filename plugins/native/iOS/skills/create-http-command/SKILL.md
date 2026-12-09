---
name: create-http-command
description: 创建标准的网络请求命令类（CMD），符合 YCMath-iOS 项目的网络请求规范。在用户需要调用后端接口、创建网络请求、添加 API 时使用。触发词：创建接口、网络请求、CMD、API 调用、后端接口。
---

# 创建 HTTP 命令类

为 YCMath-iOS 创建符合规范的网络 CMD。**代码唯一真相是样板间** `.swift`，本 skill 只规定放置规则与胶水点。

## 前置检查

1. **输出差异清单**（见 `ycmath-ios-dev-assistant` SKILL）
2. **复制样板间**（不走 MCP）：
   - GET → `ycmath-ios-dev-assistant/references/samples/http-cmd-get/`
   - POST（及带参 / Response Model）→ `references/samples/http-cmd-post/`
   - PUT / DELETE / PATCH：以 POST 或 GET 样板为底，只改 `requestMethod()`（必要时对照工程邻近 CMD）
   - 规矩：`references/rules/common.md` + `swift.md` / `objc.md` 网络节
3. **收集信息**（未提供时）：用途、路径、方法、参数、是否要 Response Model、放置目录

## CMD 放置规则

| 类型 | 目录 |
|------|------|
| 系统配置 | `HttpCommands/SystemConfigCMD/` |
| 登录注册 | `HttpCommands/LoginAndRegistCMD/` |
| 学习相关 | `HttpCommands/StudyRelativeCMD/` |
| 试用机会 | `HttpCommands/TrialChanceCMD/` |
| 用户能力 | `HttpCommands/UserAblityCMD/` |
| 通用 | `HttpCommands/` |
| 模块专属 | `VC/模块名/CMD/` 或 `Managers/模块名/CMD/` |

## 创建步骤（缝合）

1. 按方法打开对应样板间 `README` + `.swift`
2. 复制到目标目录并改文件名 / 类名
3. **只改胶水点**（见样板 README）；继承与 Method 骨架不动
4. 需要复杂响应时再复制 `YCFeatureDemoPostResponseModel.swift`，对齐接口 `data`
5. 交付：路径 + 相对样板改了什么 + 调用示例一句

### 胶水点速查

| 位置 | 改什么 |
|------|--------|
| 类名 / 文件名 | `YCFeatureDemo*CMD` → 真实名 |
| `requestUrl()` | 相对路径（**不含** Host / 完整 `https://`） |
| 属性 / `init` / `requestArgument()` | 真实参数（仅非 nil） |
| `requestMethod()` | GET / POST / … |
| Model + `parseResponse` | 对齐接口字段（可选） |

### 禁止

- 写死 Host（交给 `YCNetWorkURLUtil`）
- 另起 Request 基类
- 凭本 skill 旧内联模板生成（以样板间文件为准）

## 命名

- 查询：`YCGet…CMD` / `YCQuery…CMD`
- 创建：`YCCreate…CMD` / `YCAdd…CMD`
- 更新：`YCUpdate…CMD`；删除：`YCDelete…CMD`
- 文件：`YC功能名CMD.swift`；响应：`YC功能名ResponseModel.swift`

## 注意事项

- 中文注释精炼；OC 互调加 `@objc` / `@objcMembers`
- 参数用可选类型，避免强制解包
- 只新建任务相关文件
- 高级能力（自定义 Header、超时、上传）到工程搜邻近 `YCMathRequest` 子类照抄，勿在 skill 里维护第二套模板

## 检查清单

- [ ] 已输出差异清单并复制样板间
- [ ] `requestUrl` 无 Host
- [ ] Method / 参数 / Model 与接口一致
- [ ] 调用方式与模块现状一致（`startWithCompletionBlock` 等）

## 示例

**请求**：「获取用户信息」→ 复制 `http-cmd-get`（或带 path 参数的邻近 GET）→ 类名 `YCGetUserInfoCMD`，`requestUrl` = `usercore/user/...` → 落地 `HttpCommands/` 或模块 `CMD/`。
