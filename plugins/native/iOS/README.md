# iOS Skills

洋葱数学 iOS（YCMath-iOS）相关 Cursor Agent Skill：覆盖**日常开发助手**、**页面/弹框/CMD/桥**、**播放器插件**、**发版 / 子库发版**、**OpenSpec**、**Meegle 缺陷修复**。

源码目录：本仓库 `iOS/`。安装后：
1. 作为 Cursor 本地插件挂到 `~/.cursor/plugins/local/ycmath-ios`（commands / hooks / rules / skills）
2. 各 Skill 再软链到 `~/.cursor/skills/`（Agent 个人 Skill 发现路径）
3. 各 Command 再软链到 `~/.cursor/commands/`（全局斜杠命令发现路径）
4. 各 Rule 再软链到 `~/.cursor/rules/`
5. Hook 脚本软链到 `~/.cursor/hooks/`，并把 `hooks.json` **合并**进 `~/.cursor/hooks.json`（不覆盖本机已有钩子）

**不要**把 Skill、Command、Hook 或 Rule 放进业务工程的 `.cursor/`；维护只改 NativeSkills，各机运行 `./iOS/scripts/install.sh`。

## Skill 一览

| Skill | 类型 | 说明 |
|-------|------|------|
| [ycmath-ios-dev-assistant](skills/ycmath-ios-dev-assistant/) | 入口 | YCMath-iOS 日常开发助手（样板间 / SwitchUI / 踩坑库） |
| [create-switchui-page](skills/create-switchui-page/) | 页面 | 创建 SwitchUI 声明式页面（VC + VM + 路由） |
| [create-http-command](skills/create-http-command/) | 网络 | 创建标准网络请求 CMD |
| [create-bottom-alert-view](skills/create-bottom-alert-view/) | UI | 底部弹框 / Action Sheet |
| [create-center-alert-view](skills/create-center-alert-view/) | UI | 中间弹框 |
| [add-breakpoint-adaptation](skills/add-breakpoint-adaptation/) | UI | 横竖屏 / iPad 断点适配 |
| [add-h5-bridge-enhancement](skills/add-h5-bridge-enhancement/) | 桥 | H5 Riki / WKWebView 增强 |
| [create-login-plugin](skills/create-login-plugin/) | 登录 | 登录模块插件 |
| [create-healthkit-endpoint](skills/create-healthkit-endpoint/) | 基建 | HealthKit Endpoint |
| [maintain-ai-camera](skills/maintain-ai-camera/) | 业务 | AI 相机模块维护 |
| [write-video-player-plugin](skills/write-video-player-plugin/) | 播放器 | YCPlatformVideoPlugins 播放器插件 |
| [ycmath-ios-release-gitflow](skills/ycmath-ios-release-gitflow/) | 发版 | 主工程 GitFlow / 版本发布 |
| [ycmath-pod-slave-release](skills/ycmath-pod-slave-release/) | 发版 | CocoaPods 子库发版 / 合入 Podfile |
| [ios-meegle-bugfix](skills/ios-meegle-bugfix/) | 工作流 | Meegle【I】缺陷批量修复 |
| [openspec-explore](skills/openspec-explore/) | OpenSpec | Explore 模式 |
| [openspec-propose](skills/openspec-propose/) | OpenSpec | 一键提出变更 |
| [openspec-apply-change](skills/openspec-apply-change/) | OpenSpec | 按任务实现变更 |
| [openspec-archive-change](skills/openspec-archive-change/) | OpenSpec | 归档已完成变更 |

## 如何安装

```bash
# 在任意 NativeSkills checkout 下执行（脚本路径固定在 iOS/scripts/）
./iOS/scripts/install.sh --dry-run
./iOS/scripts/install.sh
```

默认会：

1. 把整个 **NativeSkills 工程**复制到 `~/Documents/NativeSkills`（已在该路径则跳过复制）
2. 把 `iOS/` 作为 Cursor Plugin 软链到 `~/.cursor/plugins/local/ycmath-ios`（加载 `skills/`、`commands/`、`hooks/`、`rules/`）
3. 把 `iOS/skills/*` 软链到 `~/.cursor/skills/`，保证 Agent 立刻发现 Skill
4. 把 `iOS/commands/*.md` 软链到 `~/.cursor/commands/`，保证斜杠命令立刻可用
5. 把 `iOS/rules/*.mdc` 软链到 `~/.cursor/rules/`
6. 把 `iOS/hooks/*.sh` 软链到 `~/.cursor/hooks/`，并把 `hooks.json` 合并进 `~/.cursor/hooks.json`（保留本机已有钩子，例如 CRG）

| 选项 | 作用 |
|------|------|
| `--replace-existing` | 覆盖非法目标仓或冲突的同名本地插件 / skill / command / rule / hook |
| `--skip-copy` | 不复制工程，只装软链 |
| `--skip-link` | 只复制到 `~/Documents`，不改 Cursor 本地插件 |
| `--dry-run` | 只打印计划 |

环境变量：`NATIVE_SKILLS_HOME`（默认 `~/Documents/NativeSkills`）、`CURSOR_PLUGIN_DIR`（默认 `~/.cursor/plugins/local`）、`CURSOR_SKILLS_DIR`、`CURSOR_COMMANDS_DIR`、`CURSOR_RULES_DIR`、`CURSOR_HOOKS_DIR`、`CURSOR_HOOKS_JSON`。

### 3. 敏感配置

- `ycmath-pod-slave-release`：复制 `config/gitlab.example.json` → 本机 `config/gitlab.json` 或 `~/.config/ycmath-native/ycmath-pod-slave-release/gitlab.json`；也可用 `GITLAB_PRIVATE_TOKEN` / `YC_GITLAB_TOKEN`。
- `onion-appstore-submit`：复制 `config.example.env` → `~/.config/ycmath-ios/appstore-submit.env`，`ASC_PRIVATE_KEY` 指向本机 `.p8`；禁止提交 `config.env` / `*.p8`。
- `ios-meegle-bugfix`：参考其 `config.example.json` 生成本地 `config.local.json`。

## 同步到 Multica

```bash
cd /path/to/nativeskills
./iOS/scripts/sync-to-multica.sh --dry-run   # 预览：仓 → Multica
./iOS/scripts/sync-to-multica.sh             # 优先公司；未 setup 则自动回退官方 Cloud
./iOS/scripts/sync-to-multica.sh --cloud --skip-assign
./iOS/scripts/sync-to-multica.sh --company   # 强制公司（未 setup 会报错提示）
```

- 默认：优先公司 profile；未配置且官方已登录则自动 `--cloud`  
- `--company`：profile `desktop-multica.yc345.tv` + 公司 workspace  
- `--cloud`：官方 `api.multica.ai`（不加 `--profile`）  
- `--profile NAME`：显式指定 CLI profile  

环境变量：`MULTICA_IOS_AGENT_ID`（默认 iOS Agent）、`MULTICA_WORKSPACE_ID`、`MULTICA_PROFILE`、`MULTICA_TARGET=company|cloud`。

## 从 Multica 拉回

若在 Multica 上改了 skill，可写回 `NativeSkills/iOS/skills`：

```bash
./iOS/scripts/pull-from-multica.sh --dry-run
./iOS/scripts/pull-from-multica.sh
./iOS/scripts/pull-from-multica.sh --cloud
./iOS/scripts/pull-from-multica.sh --name ycmath-ios-dev-assistant
./iOS/scripts/pull-from-multica.sh --prune   # 删除远端已无、本地仍有的附属文件（保留 gitlab.json）
```

只拉 `config.managed_by=yc-ios-skill` 的 skill（即本仓库 sync 上去的）。拉回后请 `git diff` 再提交。

## 来源说明

自 YCMath 中学工程导入；原有 `ios-meegle-bugfix` 保留。业务仓不再存放 Skill。
