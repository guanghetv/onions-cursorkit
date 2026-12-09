# 分支模型

来源：[iOS GitFlow](https://guanghe.feishu.cn/docs/doccn55KDI7XqTIAal2CXEjVH3c)。

## 六类分支

### Master — `onionMaster`

- **作用**：保存每个版本发版代码并打 Tag 记录。
- **文档名**：OnionMaster；**远程实际名**：`onionMaster`（以 `git ls-remote` 为准）。
- **谁写入**：仅发版完成 / HotFix 完成后从 `Releaseing` 合入；禁止日常 feature 直合。

### Release — `Releaseing`

- **作用**：提审中的分支。
- **拼写**：固定 `Releaseing`（历史命名，不要「纠正」为 `Releasing`）。
- **谁写入**：发版时从 `preRelease` 合入；HotFix 经 hotfix 分支合入后再进 Master。

### PreRelease — `preRelease`

- **作用**：当前迭代待上线内容。
- **说明**：`origin/HEAD` → `origin/preRelease`，日常集成主干。
- **谁写入**：`dev/<版本>` / 已测完的 `feat/*` 合入；HotFix 上线后回灌。

### Develop — `dev/<版本号>`

- **作用**：开发测试分支。
- **示例**：`dev/7.114.0`
- **谁写入**：同版本多个 `feat/*` 合入此分支做联调/测试，再合入 `preRelease`。

### Feature — `feat/<版本号>/<业务英文缩写>`

- **作用**：开发业务分支。
- **示例**：`feat/7.114.0/webview`、`feat/7.113.0/networkCheck`
- **缩写**：短英文，小驼峰或全小写单词即可；禁止空格与中文。
- **基线**：优先从对应 `dev/<版本号>` 拉出；若该 dev 尚未创建，从最新 `preRelease` 拉出并在回复中说明。

### HotFix — `hotfix/<版本号>`

- **作用**：热修复版本分支。
- **示例**：`hotfix/7.113.1`（版本号一般为线上 patch）
- **基线**：从 `onionMaster` 上对应 Tag / 发版点拉出（见流程图）。

## 与其它 Skill 的关系

| Skill | 差异 |
|-------|------|
| `create-feature-branch` | 按飞书需求生成 `feat/<迭代>-<名>-m-<ID>` 等命名；**YCMath 发版仓库**以本文档的 `feat/<版本号>/<缩写>` 为准 |
| `ycmath-ios-dev-assistant` | 写业务代码；分支策略仍服从本 GitFlow |

若用户同时给飞书需求链接又要求符合本 GitFlow：分支名用 `feat/<版本号>/<缩写>`，飞书 ID 可写在 commit / MR 描述中，**不要**混用两套路径格式。

## 命名校验

创建分支前用正则自检：

```text
dev/<x.y.z>
feat/<x.y.z>/<ascii-slug>
hotfix/<x.y.z>
```

其中 `<x.y.z>` = `\d+\.\d+\.\d+`，`<ascii-slug>` = `[A-Za-z][A-Za-z0-9_-]*`。
