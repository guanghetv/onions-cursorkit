# NativeSkills

原生三端（iOS / Android / Harmony）效率提升 Skill 仓库：沉淀可复用的 Agent Skill，覆盖**线上 bug 修复**、**迭代缺陷修复**、**崩溃统计与排查**等日常研发提效场景。

Skill 面向 [Cursor](https://cursor.com) / Claude 等 Agent 使用；每个 Skill 目录内含 `SKILL.md`（Agent 执行规范）及可选的 `README.md`（给人看的使用说明）。

## 仓库结构

```text
nativeskills/
├── iOS/          # iOS 相关 Skill（skills / commands / rules / hooks / scripts）
├── Android/      # Android 相关 Skill（skills / rules / scripts）
├── Harmony/      # HarmonyOS 相关 Skill（skills / commands / rules / hooks / scripts）
└── README.md
```

按端隔离存放；各端 Skill 放在对应 `*/skills/` 下。跨端通用能力可后续新增 `common/`（当前未启用）。

## Skill 一览

| 端 | Skill | 状态 | 说明 |
|----|-------|------|------|
| iOS | [ios-meegle-bugfix](iOS/skills/ios-meegle-bugfix/) | 可用 | 从飞书项目（Meegle）批量/单条修复标题含 `[I]` / `【I】` 的待修复缺陷，并完成 commit → push → GitLab MR |
| Android | [Android/](Android/)（skills / android-base-info） | 可用 | 洋葱 Android Skills；缺陷自动修路由表见 `Android/android-base-info/` |
| Harmony | [hm-harmony-app-guide](Harmony/skills/hm-harmony-app-guide/) | 可用 | HarmonyOS / ArkTS 应用架构与编码规范 |
| Harmony | [hm-yc-network](Harmony/skills/hm-yc-network/) 等 `hm-yc-*` | 可用 | `@yangcong` 私仓 SDK 使用指南（network / router / preference / uikit / popup / point / switchconfig / download / aisdk / utils） |
| Harmony | [hm-har-debug](Harmony/skills/hm-har-debug/) | 可用 | HAR 调试包（库 + 分支） |
| Harmony | [hm-har-release](Harmony/skills/hm-har-release/) | 可用 | HAR 正式包（库 + Tag） |
| Harmony | [hm-huawei-crash-mr-feishu](Harmony/skills/hm-huawei-crash-mr-feishu/) | 可用 | 华为 AGC 线上崩溃查询与修复闭环（MR + 飞书通知） |
| Harmony | [hm-iteration-harmony-bug-fix](Harmony/skills/hm-iteration-harmony-bug-fix/) | 可用 | 飞书项目迭代视图鸿蒙 BUG 修复闭环 |

完整安装与用法见 [Harmony/README.md](Harmony/README.md)。

## 典型场景

- **迭代缺陷修复**：对接 Meegle / 飞书项目视图，按标题标记与状态过滤，批量或单条修 bug 并开 MR
- **线上问题排查**：结合日志、诊断链路定位线上缺陷并落地修复
- **崩溃统计与分析**：拉取崩溃数据、归类归因、输出修复建议或自动建单

具体能力以各 Skill 目录内文档为准。

## 如何使用

### 1. 安装到本机 Agent Skill 目录

推荐用各端安装脚本（与 iOS 一致：复制工程 + 软链 Plugin / Skills）：

```bash
# iOS
./iOS/scripts/install.sh

# Harmony
./Harmony/scripts/install.sh

# Android（rsync 同步到 ~/.cursor/skills）
./Android/scripts/install.sh
```

也可手动软链单个 Skill，例如：

```bash
ln -sfn "$(pwd)/Harmony/skills/hm-huawei-crash-mr-feishu" ~/.cursor/skills/hm-huawei-crash-mr-feishu
```

安装后，在对话中直接描述目标（如「修 iOS【I】缺陷」「修改鸿蒙端线上 bug」「按规范写网络请求」），Agent 会按 `SKILL.md` 触发对应流程。

### 2. 阅读该 Skill 的使用说明

每个 Skill 通常包含：

| 文件 | 用途 |
|------|------|
| `SKILL.md` | Agent 执行规范（触发条件、步骤、约束） |
| `README.md` | 给人看的安装、配置、使用说明（如有） |
| `config.example.json` | 本机路径 / 默认视图等配置模板（如有） |
| `references/` | 仓库映射、字段说明、MR 规范等参考文档（如有） |
| `scripts/` | 辅助脚本（如有） |

以 [ios-meegle-bugfix](iOS/skills/ios-meegle-bugfix/README.md) 为例：先按该 README 配置 `config.local.json`、登录 `meegle` CLI，再在 Cursor 中发起修复任务。

## 新增 Skill 约定

1. **按端落目录**：放入 `iOS/skills/`、`Android/skills/` 或 `Harmony/skills/`，目录名使用小写短横线，如 `android-crash-stats`
2. **必须有 `SKILL.md`**：含 frontmatter（`name`、`description`），`description` 写清触发场景，便于 Agent 自动选用
3. **建议附 `README.md`**：写清前置工具、配置项、示例对话、不会自动做的事
4. **敏感信息不上库**：本机路径、Token、Webhook、私钥等放 `config.local.json` / `*.env` / `~/.config/...`，并在 Skill 的 `.gitignore` 中忽略；仓库只保留 `config.example.*` / `*.example.json`
5. **在本 README 的「Skill 一览」中登记**：名称、状态、一句话说明

## 贡献

1. 在对应端目录下新增或修改 Skill
2. 自测触发描述与关键流程（可配合 `evals/`）
3. 更新本 README 的 Skill 一览
4. 提交 MR 到本仓库

Commit 信息请使用 Conventional Commits，描述使用简体中文，例如：

```text
feat(iOS): 新增 ios-meegle-bugfix 缺陷批量修复 Skill
docs: 完善仓库 README 与 Skill 一览
```

## 相关链接

- GitLab：https://gitlab.yc345.tv/harmony/AI/nativeskills
- 飞书项目（Meegle）：https://project.feishu.cn
