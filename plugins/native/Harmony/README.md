# Harmony Skills

HarmonyOS（YCMathHarmony）相关 Cursor Agent Skill：覆盖**应用开发规范**、**@yangcong 私仓 SDK 用法**、**HAR 调试/正式包**、**华为 AGC 线上崩溃修复**、**迭代鸿蒙 BUG 修复**。

源码目录：本仓库 `Harmony/`。安装后：
1. 作为 Cursor 本地插件挂到 `~/.cursor/plugins/local/ycmath-harmony`（commands / hooks / rules / skills）
2. 各 Skill 再软链到 `~/.cursor/skills/`（Agent 个人 Skill 发现路径）
3. 各 Command 再软链到 `~/.cursor/commands/`（全局斜杠命令发现路径）
4. 各 Rule 再软链到 `~/.cursor/rules/`
5. Hook 脚本软链到 `~/.cursor/hooks/`，并把 `hooks.json` **合并**进 `~/.cursor/hooks.json`（不覆盖本机已有钩子）

**不要**把 Skill、Command、Hook 或 Rule 放进业务工程的 `.cursor/`；维护只改 NativeSkills，各机运行 `./Harmony/scripts/install.sh`。

## 目录结构

```text
Harmony/
├── .cursor-plugin/          # Cursor 本地插件清单
├── skills/                  # Agent Skills（权威副本）
├── commands/                # 斜杠命令（可选）
├── rules/                   # Cursor Rules（可选）
├── hooks/                   # Cursor Hooks（可选）
├── scripts/install.sh       # 安装脚本
└── README.md
```

## Skill 一览

| Skill | 类型 | 说明 |
|-------|------|------|
| [hm-harmony-app-guide](skills/hm-harmony-app-guide/) | 开发规范 | ArkTS 架构、分层、编码约束；具体 SDK API 见各 `hm-yc-*` |
| [hm-yc-network](skills/hm-yc-network/) | SDK | `@yangcong/okhttpnet` 网络请求 |
| [hm-yc-router](skills/hm-yc-router/) | SDK | `@yangcong/router` 路由跳转 |
| [hm-yc-preference](skills/hm-yc-preference/) | SDK | `@yangcong/preference` 本地存储 |
| [hm-yc-uikit](skills/hm-yc-uikit/) | SDK | `@yangcong/uikit` UI 组件 |
| [hm-yc-popup](skills/hm-yc-popup/) | SDK | `@yangcong/popup` 自定义弹层 |
| [hm-yc-point](skills/hm-yc-point/) | SDK | `@yangcong/ycpoint` 埋点上报 |
| [hm-yc-switchconfig](skills/hm-yc-switchconfig/) | SDK | `@yangcong/switchconfig` 远程开关 |
| [hm-yc-download](skills/hm-yc-download/) | SDK | `@yangcong/download` 下载队列 |
| [hm-yc-aisdk](skills/hm-yc-aisdk/) | SDK | `@yangcong/aisdk` AI 能力 |
| [hm-yc-utils](skills/hm-yc-utils/) | SDK | `@yangcong/utils` 通用工具 |
| [hm-har-debug](skills/hm-har-debug/) | HAR | 调试包：按库/分支打 `har-debug` |
| [hm-har-release](skills/hm-har-release/) | HAR | 正式包：按库/Tag 打 `har-release` |
| [hm-huawei-crash-mr-feishu](skills/hm-huawei-crash-mr-feishu/) | 工作流 | AGC 线上崩溃查询 / Top 崩溃修复 / GitLab MR / 飞书通知 |
| [hm-iteration-harmony-bug-fix](skills/hm-iteration-harmony-bug-fix/) | 工作流 | 飞书项目迭代视图鸿蒙 BUG 修复闭环 |

人工可读的应用规范文档：[Harmony 应用开发规范指南](https://guanghe.feishu.cn/docx/LoDqd0TeQodJd8xXCJmcDOuAnFf)。

## 如何安装

```bash
# 在任意 NativeSkills checkout 下执行（脚本路径固定在 Harmony/scripts/）
./Harmony/scripts/install.sh --dry-run
./Harmony/scripts/install.sh
```

默认会：

1. 把整个 **NativeSkills 工程**复制到 `~/Documents/NativeSkills`（已在该路径则跳过复制）
2. 把 `Harmony/` 作为 Cursor Plugin 软链到 `~/.cursor/plugins/local/ycmath-harmony`（加载 `skills/`、`commands/`、`hooks/`、`rules/`）
3. 把 `Harmony/skills/*` 软链到 `~/.cursor/skills/`，保证 Agent 立刻发现 Skill
4. 把 `Harmony/commands/*.md` 软链到 `~/.cursor/commands/`，保证斜杠命令立刻可用
5. 把 `Harmony/rules/*.mdc` 软链到 `~/.cursor/rules/`
6. 把 `Harmony/hooks/*.sh` 软链到 `~/.cursor/hooks/`，并把 `hooks.json` 合并进 `~/.cursor/hooks.json`（保留本机已有钩子）

| 选项 | 作用 |
|------|------|
| `--replace-existing` | 覆盖非法目标仓或冲突的同名本地插件 / skill / command / rule / hook |
| `--skip-copy` | 不复制工程，只装软链 |
| `--skip-link` | 只复制到 `~/Documents`，不改 Cursor 本地插件 |
| `--dry-run` | 只打印计划 |

环境变量：`NATIVE_SKILLS_HOME`（默认 `~/Documents/NativeSkills`）、`CURSOR_PLUGIN_DIR`（默认 `~/.cursor/plugins/local`）、`CURSOR_SKILLS_DIR`、`CURSOR_COMMANDS_DIR`、`CURSOR_RULES_DIR`、`CURSOR_HOOKS_DIR`、`CURSOR_HOOKS_JSON`。

### 工作区要求（工作流 Skill）

`hm-huawei-crash-mr-feishu`、`hm-iteration-harmony-bug-fix` 会改 **YCMathHarmony** 主工程（及可选 HAR 仓）：

- 请在 Cursor 中打开 **YCMathHarmony** 作为工作区再触发
- 主工程根目录默认取当前工作区的 `git rev-parse --show-toplevel`
- 也可显式指定：`export AGC_REPO_ROOT=/path/to/YCMathHarmony`（或 `YCMATH_HARMONY_ROOT`）

凭证与本机配置（Webhook、AGC、GitLab Token、Jenkins Token 等）放在用户目录或本机 gitignore 文件，禁止入库。例如：

- `~/.config/ycmath-harmony/huawei-crash.env`
- `~/.config/ycmath-harmony/iteration-bug-fix.env`
- `~/.config/ycmath-harmony/perf-memory-scan.env`
- `~/.config/ycmath-native/hm-har-debug/`、`hm-har-release/`（`jenkins.json` / `gitlab.json`）

细节见各 Skill 内的 `使用说明.md` / `reference.md` / `*.example.json`。

## 怎么用

在 Cursor 对话里直接说目标即可，例如：

| 场景 | 示例说法 |
|------|----------|
| 写业务页 / 接 SDK | 「按 Harmony 规范加一个网络请求页」→ 会读 `hm-harmony-app-guide` + 对应 `hm-yc-*` |
| 查崩溃率 | 「当前最新版本崩溃率是多少」 |
| 修线上崩溃 | 「帮我修改鸿蒙端的线上 bug」/「修复 7.x.x 的 Top 崩溃」 |
| 修迭代 BUG | 「修复迭代鸿蒙 BUG」；指定单条时带上飞书 issue 链接与目标分支 |
| 打 HAR 调试包 | `/hm-har-debug ycweb feat/testskill` |
| 打 HAR 正式包 | `/hm-har-release ycweb TAG_V1.9.0` |

SDK 类 Skill 在编写/修改涉及该能力的 ArkTS 代码时由 Agent 自动读取，一般无需手动 `@`。

## 与业务工程的关系

- **权威副本在本仓库**；YCMathHarmony 工程内不再保留 `.cursor/skills` 业务 Skill
- 更新 Skill：在本仓库改 → 推送 → 本机软链自动指向最新内容（软链目标为本仓库目录时）
- 新增 Skill：放在 `Harmony/skills/<skill-name>/`，补 `SKILL.md`，并更新本 README 与仓库根 README 的一览表

## 相关链接

- 仓库根说明：[../README.md](../README.md)
- GitLab：https://gitlab.yc345.tv/harmony/AI/nativeskills
- 崩溃修复说明文档：见 [hm-huawei-crash-mr-feishu/使用说明.md](skills/hm-huawei-crash-mr-feishu/使用说明.md)
- 迭代 BUG 使用姿势：见 [hm-iteration-harmony-bug-fix/使用说明.md](skills/hm-iteration-harmony-bug-fix/使用说明.md)
