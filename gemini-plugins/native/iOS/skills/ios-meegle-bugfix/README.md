# ios-meegle-bugfix 使用说明

面向 Cursor Agent 的 iOS 缺陷修复 Skill：从飞书项目（Meegle）拉取标题含 `[I]` / `【I】` 且状态为「待修复」的缺陷，在洋葱学园相关 iOS 工程中定位与修改，并完成 **commit → push → GitLab MR**。

Skill 安装路径（个人）：

```text
~/.cursor/plugins/local/ycmath-ios/skills/ios-meegle-bugfix/
```

---

## 1. 能做什么

| 能力 | 说明 |
|------|------|
| 批量扫视图 | 默认扫 `ycapp` 空间缺陷视图，过滤 iOS 标题标记 |
| 单条详情 | 粘贴飞书缺陷详情 URL，只修这一条（仍需标题含 `[I]`/`【I】`） |
| 多 App | 洋葱学园 / 教师版 / 合作校，按 `App_name` 选主工程 |
| 组件化 | 改动可在主工程，也可在 `YCLibrary` 子库 |
| 缺仓库自动 clone | 本地没有工程时，从 GitLab `ios` / `teacher/iOS` 组拉取 |
| 交付物 | 远程分支 + MR；可选在 Meegle 缺陷下评论 MR 链接 |

**不会**默认做的事：

- 自动把缺陷流转为「已解决」（除非你明确要求）
- 强行 stash 脏工作区（有未提交改动时跳过该条并报告）

---

## 2. 前置条件

### 2.1 工具

| 工具 | 用途 |
|------|------|
| [Cursor](https://cursor.com) | 加载并执行本 Skill |
| `meegle` CLI | 查询/评论飞书项目缺陷（需能登录 `project.feishu.cn`） |
| `git` + GitLab SSH | clone / push / 开 MR（`gitlab.yc345.tv`） |

检查 Meegle 登录：

```bash
meegle auth status --format json
# 未登录：
meegle auth login --device-code --host project.feishu.cn
```

检查 GitLab SSH：

```bash
ssh -T git@gitlab.yc345.tv
```

### 2.2 本机目录约定

| 角色 | 含义 | 典型内容 |
|------|------|----------|
| 主工程根 | 三个 App 仓库的父目录 | `YCMath-iOS`、`onionTeacher-iOS`、`onionschool-ios` |
| 子库根 | 组件化 Pod 源码父目录 | `YCPlatformNetwork`、`SwitchUI` 等 |

路径通过 **`config.local.json`** 配置（见下一节），不要写死在对话里以外的地方。

### 2.3 App 映射

| 飞书 `App_name` | 本地目录 | GitLab |
|-----------------|----------|--------|
| 洋葱学园 | `YCMath-iOS` | `ios/apps/YCMath-iOS` |
| 教师版 | `onionTeacher-iOS` | `teacher/iOS/onionTeacher-iOS` |
| 合作校 | `onionschool-ios` | `teacher/iOS/onionschool-ios` |

同目录下若有 `YCMath-iOS 2`、`YCMath-iOS5` 等副本：**默认只用无后缀规范名**。

---

## 3. 安装与配置

### 3.1 确认 Skill 已安装

目录应类似：

```text
~/.cursor/plugins/local/ycmath-ios/skills/ios-meegle-bugfix/
├── README.md                 ← 本文档
├── SKILL.md                  ← Agent 执行指令（权威流程）
├── config.example.json       ← 配置模板
├── config.local.json         ← 本机私有配置（改这个）
├── .gitignore
├── evals/
└── references/
    ├── config.md
    ├── clone-repos.md
    ├── clone-urls.tsv
    ├── repo-map.md
    ├── meegle-fields.md
    └── gitlab-mr.md
```

若只有 `config.example.json`、还没有本地配置：

```bash
cp ~/.cursor/plugins/local/ycmath-ios/skills/ios-meegle-bugfix/config.example.json \
   ~/.cursor/plugins/local/ycmath-ios/skills/ios-meegle-bugfix/config.local.json
```

然后用编辑器改 `config.local.json` 里的路径。

### 3.2 配置文件 `config.local.json`

示例：

```json
{
  "ios_root": "/Users/你的用户名/Desktop/iOS",
  "yclibrary_root": "/Users/你的用户名/Desktop/YCLibrary",
  "default_project_key": "ycapp",
  "default_view_id": "UMuTxtRVR",
  "app_base_branch": "preRelease",
  "lib_base_branches": ["master", "main"]
}
```

| 字段 | 说明 |
|------|------|
| `ios_root` | 主工程根目录 |
| `yclibrary_root` | 子库根目录 |
| `default_project_key` | 默认 Meegle 空间（如 `ycapp`） |
| `default_view_id` | 默认缺陷视图 ID |
| `app_base_branch` | 主工程建分支基线（默认 `preRelease`） |
| `lib_base_branches` | 子库基线候选，按顺序取第一个存在的分支 |

路径支持 `~`（如 `~/Desktop/iOS`）。`config.local.json` 已在 `.gitignore` 中，适合本机私有路径，不要提交到共享仓库。

更细说明：[references/config.md](references/config.md)。

### 3.3 路径解析优先级（高 → 低）

1. **当前对话**里你明确指定的路径 / 分支  
2. **`config.local.json`**  
3. **环境变量** `IOS_ROOT` / `YCLIBRARY_ROOT`  
4. **默认** `$HOME/Desktop/iOS`、`$HOME/Desktop/YCLibrary`

### 3.4 可选：环境变量

若不想改 JSON，也可在 `~/.zshrc` 中：

```bash
export IOS_ROOT="$HOME/Desktop/iOS"
export YCLIBRARY_ROOT="$HOME/Desktop/YCLibrary"
```

注意：只要存在 `config.local.json`，其优先级高于环境变量。

---

## 4. 怎么用（对话示例）

在 Cursor 中打开任意工作区，用自然语言触发即可（也可 `@ios-meegle-bugfix`）。

### 4.1 批量修视图里所有【I】待修复

```text
用 ios-meegle-bugfix 处理
https://project.feishu.cn/ycapp/issueView/UMuTxtRVR
```

或不贴链接（走 `config.local.json` 默认视图）：

```text
批量修一下【I】待修复的 iOS 缺陷
```

### 4.2 只修单条

```text
修这条 iOS 缺陷：
https://project.feishu.cn/ycapp/issue/detail/7068775686
```

### 4.3 指定基线或路径（覆盖配置）

```text
基于 Releaseing 修这条【I】缺陷：<URL>
主工程用 /Users/me/code/iOS，子库用 /Users/me/code/YCLibrary
```

### 4.4 期望 Agent 输出

开始改代码前，应先给出清单，例如：

| ID | 标题 | App | 迭代 | 优先级 |
|----|------|-----|------|--------|
| … | 【I】… | 洋葱学园 | 7.114.0 | P1 |

结束后汇总：仓库、分支、MR URL、成功/跳过/失败原因。

---

## 5. 标准工作流（Agent 侧）

详细步骤以 [SKILL.md](SKILL.md) 为准，用户侧只需知道大致阶段：

```text
0. Meegle 登录 + URL 解析（禁止手拆 URL）
1. 拉视图 / 详情 → 过滤【I】+「待修复」→ 输出清单
2. 逐条：读字段 → 选仓库（缺则 clone）→ 建分支 → 改代码 → commit/push/MR
3. 汇总；可选 Meegle 评论 MR 链接
```

### 5.1 过滤规则

须**同时**满足：

1. 标题匹配：`[I]` 或 `【I】`（正则 `[\[【]\s*I\s*[\]】]`）  
2. 状态 = `待修复`  
3. （辅助）`Bug端分类` = iOS；与标题冲突时以标题为准并在汇总注明  

### 5.2 分支与提交

| 项 | 主工程 | 子库 |
|----|--------|------|
| 基线 | `preRelease`（可配置 / 对话覆盖） | `master`，否则 `main` |
| 新分支 | `fix/<规划迭代>/<短描述>` | 同左 |
| MR target | `preRelease` | 与基线一致 |
| Commit | Conventional Commits，中文描述；`scope` **必须小写**（commitlint） |

示例：

```text
fix/7.113.0/help-center-title-7069076048
fix(personcenter): 我的页帮助入口文案改为需要帮助
```

### 5.3 MR 描述格式

不要用 push options 写长描述（易出现字面量 `%0A`）。推荐 push 后网页粘贴，结构为：

- Bug 地址  
- Bug 原因（含复现 / 实际 / 预期表）  
- Bug 修复方式  
- 验证计划  

模板见 [references/gitlab-mr.md](references/gitlab-mr.md)。

### 5.4 本地缺仓库时

Agent 应按 [references/clone-repos.md](references/clone-repos.md) 从下列组 clone，**禁止编造 Git 地址**：

- https://gitlab.yc345.tv/ios  
- https://gitlab.yc345.tv/teacher/iOS  

已知 SSH 映射见 [references/clone-urls.tsv](references/clone-urls.tsv)。

---

## 6. Meegle 字段速查

常用 `field_key`（空间 `ycapp` / 类型 `issue`）：

| field_key | 名称 | 用途 |
|-----------|------|------|
| `field_eb1e79` | App_name | 选主工程 |
| `field_e74640` | 复现步骤 | 定位 |
| `field_3c0df2` | 预期结果 | 验收 |
| `field_6ca273` | 实际结果 | 对比 |
| `planning_sprint` | 规划迭代 | 分支名版本号 |
| `bug_classification` | Bug端分类 | 确认 iOS |
| `priority` | 优先级 | 清单排序 |

完整说明：[references/meegle-fields.md](references/meegle-fields.md)。

---

## 7. 常见问题

### Q：Agent 找不到工程？

检查 `config.local.json` 的 `ios_root` / `yclibrary_root` 是否指向真实目录；或对话里直接给出绝对路径。仍没有时，应自动 clone，并确认本机 GitLab SSH 可用。

### Q：commit 被 hook 拒绝？

YCMath-iOS 等仓库的 commitlint 要求 **scope 小写**（`personcenter`，不要 `personCenter`）。按报错改 message 后重新 commit（不要随意 `--no-verify`）。

### Q：MR 描述里出现 `%0A`？

不要用 `git push -o merge_request.description=...` 传多行正文。先 create MR，再在 GitLab 网页粘贴 Markdown。

### Q：工作区不干净？

Skill 要求干净工作区才建分支。请先自行 commit / stash / 换干净副本目录，再让 Agent 继续；Agent 默认不会自动 stash。

### Q：只想改文案 / 埋点文档这类「非常规 bug」可以吗？

可以，只要缺陷标题带 `[I]`/`【I】` 且为「待修复」。Agent 会按详情里的预期结果执行（例如整理埋点 JSON）。流程仍是分支 + MR。

### Q：如何分享给同事？

分享整个 `ios-meegle-bugfix` 目录（或内部文档链接），同事复制 `config.example.json` → `config.local.json` 并改成自己的路径即可。不要分发带私人路径的 `config.local.json`。

### Q：修复结果如何通知飞书机器人？

在 `config.local.json` 配置 `feishu_bot_webhook`。每条缺陷处理完成后，Skill 会自动发送处理状态、仓库、分支和 MR 地址；发送失败会在最终汇总中说明，但不会回滚代码或 MR。

---

## 8. 相关文档索引

| 文档 | 内容 |
|------|------|
| [SKILL.md](SKILL.md) | Agent 执行规范（权威） |
| [references/config.md](references/config.md) | 本地配置字段与优先级 |
| [references/repo-map.md](references/repo-map.md) | App / 子库映射 |
| [references/clone-repos.md](references/clone-repos.md) | 缺失仓库时的 clone 流程 |
| [references/clone-urls.tsv](references/clone-urls.tsv) | 已知仓库 SSH 地址表 |
| [references/meegle-fields.md](references/meegle-fields.md) | 飞书缺陷字段 |
| [references/gitlab-mr.md](references/gitlab-mr.md) | MR 创建与描述模板 |
| [evals/evals.json](evals/evals.json) | 评测用例提示 |

---

## 9. 约束清单（必读）

- 只处理标题含 `[I]`/`【I】` 且「待修复」的缺陷。  
- 主工程默认基于 **preRelease**；子库 **master/main**。  
- 交付必须含 **远程分支 + MR**，不能只停在本地修改。  
- 缺仓库必须从官方 GitLab 组下载，禁止编造地址。  
- 批量时单条失败不阻断其余。  
- 每条修复结果必须自动发送到已配置的飞书机器人。  
- 禁止把 Pod 私有 source 账号密码写进文档、提交或 MR 描述。  
