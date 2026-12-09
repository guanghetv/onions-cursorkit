# CursorKit

洋葱私有插件市场 **`onions-plugins`**。远端仓库：

```text
https://gitlab.yc345.tv/backend/cursorkit
```

业务正文只在 `plugins/<name>/`：`skills/`、`commands/`、`rules/`。`packaging/` 把它投影成各 Agent 能安装的目录，生成物入库，禁止手改生成目录。安装优先走上述远端仓库；本仓检出只用于维护或本地调试。

各端装到的内容：

| 端 | 目录 | skills | commands | rules |
| --- | --- | --- | --- | --- |
| Cursor | `plugins/<name>/` | `skills/` | `commands/` | `rules/*.mdc`，由 Cursor 直接加载 |
| Claude Code | `claude-plugins/<name>/` | `skills/` | `commands/*.md` | `hooks/` + `scripts/onion-rules.js`。插件启用后按 Cursor 条件注入 |
| Gemini CLI | `gemini-plugins/<name>/` | `skills/` | `commands/*.toml` | `hooks/` + `scripts/onion-rules.js`。扩展启用后按 Cursor 条件注入 |
| OpenCode | `opencode-plugins/<name>/` | `skills/` | `commands/*.md` | `plugins/onion-rules`。在 `opencode.json` 的 `plugins` 里引用后按 Cursor 条件注入 |
| Pi | `pi-plugins/<name>/` | `skills/` | `prompts/*.md` | `extensions/onion-rules.js`。`pi install` 后按 Cursor 条件注入 |
| Codex | `claude-plugins/<name>/` | `skills/` | `commands/*.md` | 与 Claude Code 相同：`hooks/` + `scripts/onion-rules.js` |
| Agent Plugins | `agent-plugins/<name>/` | `skills/` | 收进 `skills/` | 收进 `skills/`（v1 无 hooks，无法按路径门控） |

Claude / Gemini / OpenCode / Pi / Codex 共用同一套语义：`alwaysApply: true` 在会话开始进入上下文；其余规则在读写文件路径命中 Cursor `globs` 时注入。Agent Plugins 1.0 只有 skills 与 MCP，rules 仍折进 skills。

## 仓库结构

| 路径 | 说明 |
| --- | --- |
| `plugins/<name>/` | 唯一正文：`rules/`、`skills/`、`commands/`、`assets/` 与 `.cursor-plugin/plugin.json` |
| `.cursor-plugin/marketplace.json` | Cursor 市场清单（`pluginRoot: plugins`） |
| `.cursor/` | 本仓库自己的编辑器配置，不是插件市场 |
| `.agents/` | Trellis 技能，不是 Agent Plugins 包 |
| `.claude-plugin/marketplace.json` | 唯一的 Claude Code 市场清单，指向 `claude-plugins/<name>/` |
| `claude-plugins/` 等 | Claude / Pi / OpenCode / Gemini 投影（入库，禁止手改） |
| `agent-plugins/<name>/` | 一个可安装的 [Agent Plugins 1.0](https://agent-plugins.org/specification) 插件：根上 `plugin.json`，组件是 `skills/` 与可选 `mcp.json` |
| `packaging/` | 投影规则与源锁 `packaging/locks/<agent>/<plugin>.json`；改源后须 `sync` / `check` |
| `docs/add-a-plugin.md` | 新增插件步骤 |
| `docs/multi-agent-plugins.md` | 多 Agent 投影与维护契约 |
| `scripts/validate-template.mjs` | Cursor 插件与市场校验 |
| `scripts/sync-guardrails.mjs` | 从 [ai-guardrails](https://gitlab.yc345.tv/) 同步前端相关插件内容 |

## 新增插件

参考 [`docs/add-a-plugin.md`](docs/add-a-plugin.md)：创建 `plugins/<插件名>/`、注册 `.cursor-plugin/marketplace.json`，校验后提交，再投影到各端：

```bash
node scripts/validate-template.mjs
python3 packaging/cli.py sync --plugin <name>
python3 packaging/cli.py check --plugin <name>
```

**建议：直接告诉 Agent 参考 `docs/add-a-plugin.md` 与仓库根 `AGENTS.md` 新增某某插件。**

## 安装使用

远端仓库固定为 `https://gitlab.yc345.tv/backend/cursorkit`。`<name>` 换成插件 ID，例如 `common`、`backend`。推荐组合在各端相同：

- **后端 / 全栈**：`common` + `backend`
- **仅通用能力**：`common`
- **前端规范 / 安全**：`common` + `frontend`
- **Figma 还原**：`fe-figma-flow`（可叠加 `fe-onion-stack`）
- **洋葱前端栈**：`fe-onion-stack`
- **Spec-Driven**：`fe-specflow` / `be-specflow`；工作区协作：`workspace-specflow`；通用 SDD：`onion-sdd`

需要本地子目录时，先克隆远端：

```bash
git clone https://gitlab.yc345.tv/backend/cursorkit.git
cd cursorkit
```

### Cursor

市场清单是仓库根 `.cursor-plugin/marketplace.json`（`name` 为 `onions-plugins`，`pluginRoot` 为 `plugins`）。把远端仓库加为 Cursor 插件市场后安装：

**Settings** → **Plugins** → 添加 / 导入 marketplace → 填入 `https://gitlab.yc345.tv/backend/cursorkit` → 选择 **onions-plugins** 中的插件 → **Add to Cursor**

跟 Agent 说：

```text
把 https://gitlab.yc345.tv/backend/cursorkit 加为 Cursor 插件市场，选择 onions-plugins 的 backend 并 Add to Cursor，安装 backend 插件。
```

这样就够了。

Cursor 直接加载 `plugins/<name>/` 里的 rules、skills、commands。

### Claude Code

市场清单是仓库根 `.claude-plugin/marketplace.json`，条目指向 `./claude-plugins/<name>`。从远端加市场后按 `插件名@onions-plugins` 安装：

```bash
claude plugin marketplace add https://gitlab.yc345.tv/backend/cursorkit.git --scope user
claude plugin install backend@onions-plugins
```

跟 Agent 说：

```text
执行 claude plugin marketplace add https://gitlab.yc345.tv/backend/cursorkit.git --scope user，再执行 claude plugin install backend@onions-plugins，安装 backend 插件。
```

这样就够了。

本仓调试可改用本地路径：`claude plugin marketplace add . --scope user`，或：

```bash
claude --plugin-dir ./claude-plugins/backend
claude plugin validate ./claude-plugins/backend
```

安装后 skills、commands 与 hooks 由插件加载。有 rules 的包含 `hooks/hooks.json` 与 `scripts/onion-rules.js`：`SessionStart` 注入 `alwaysApply: true` 的规则；`PostToolUse` 在 `Read` / `Edit` / `Write` / `Bash` 命中 `globs` 时注入其余规则。`Bash` 与 `apply_patch` 从 `command` 里解析路径。启用插件即可分发，不必再拷 `.claude/rules`。

### Gemini CLI

每个扩展是 `gemini-plugins/<name>/`，内含 `gemini-extension.json`。克隆远端后安装本地目录；安装会复制一份到 Gemini 的扩展目录，之后用 `gemini extensions update` 拉取变更。

```bash
git clone https://gitlab.yc345.tv/backend/cursorkit.git
gemini extensions install ./cursorkit/gemini-plugins/backend
```

跟 Agent 说：

```text
克隆 https://gitlab.yc345.tv/backend/cursorkit.git，再执行 gemini extensions install ./cursorkit/gemini-plugins/backend，安装 backend 插件。
```

这样就够了。

扩展启用后加载 `skills/`、`commands/*.toml`，以及 `hooks/hooks.json`。有 rules 时：`SessionStart` 注入始终生效的规则；`AfterTool` 在 `read_file` / `write_file` / `replace` 命中 `globs` 时注入其余规则。

### OpenCode

克隆远端后，在使用方项目的 `opencode.json` 或 `opencode.jsonc` 里挂上 skills 与规则插件。路径相对该配置文件所在目录，也可以写绝对路径。

```bash
git clone https://gitlab.yc345.tv/backend/cursorkit.git
```

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "skills": ["/abs/path/cursorkit/opencode-plugins/backend/skills"],
  "plugins": ["/abs/path/cursorkit/opencode-plugins/backend/plugins/onion-rules"]
}
```

跟 Agent 说：

```text
克隆 https://gitlab.yc345.tv/backend/cursorkit.git，在项目 opencode.json 里把 skills 指到 opencode-plugins/backend/skills，把 plugins 指到 opencode-plugins/backend/plugins/onion-rules，安装 backend 插件。
```

这样就够了。

commands 放在 OpenCode 的命令目录。只有源里有 `commands/` 的插件才会投影出这个目录，例如 `common`：

```bash
mkdir -p .opencode/commands
cp /abs/path/cursorkit/opencode-plugins/common/commands/*.md .opencode/commands/
```

若直接把 `opencode-plugins/<name>/` 当作 OpenCode 的工作目录，同目录的 `opencode.json` 会用 `plugins: ["./plugins/onion-rules"]` 加载规则注入插件。

### Pi

克隆远端后用本地包路径安装。`pi install` 读取 `package.json` 里的 `pi.skills`、`pi.prompts` 与 `pi.extensions`。有 commands 的插件才会写入 `pi.prompts`，例如 `onion-sdd`。有 rules 的插件写入 `pi.extensions`，指向 `extensions/onion-rules.js`。个人安装写到 `~/.pi/agent/settings.json`；加 `--local` 则写到当前项目的 `.pi/settings.json`（项目需已信任）。

```bash
git clone https://gitlab.yc345.tv/backend/cursorkit.git
pi install ./cursorkit/pi-plugins/backend
pi install ./cursorkit/pi-plugins/backend --local
```

跟 Agent 说：

```text
克隆 https://gitlab.yc345.tv/backend/cursorkit.git，再执行 pi install ./cursorkit/pi-plugins/backend，安装 backend 插件。
```

这样就够了。

`alwaysApply: true` 的规则在每次 `before_agent_start` 追加到 system prompt。其余规则在会话里 `read`、`edit` 或 `write` 的路径命中 Cursor `globs` 时注入，并留在该会话中。`backend` 里 `security-compliance` 始终注入；`go-coding-style` 只在 `**/*.go` 被读写时注入。

### Agent Plugins

`agent-plugins/<name>/` 已是可加载的 [Agent Plugins 1.0](https://agent-plugins.org/specification) 目录：根上 `plugin.json`，组件是 `skills/` 与可选 `mcp.json`。Cursor 的 rules 与 commands 都在 `skills/` 里。

从远端克隆后，按 Agent Plugins 1.0 加载该目录：

```bash
git clone https://gitlab.yc345.tv/backend/cursorkit.git
# 加载 cursorkit/agent-plugins/backend/
```

跟 Agent 说：

```text
克隆 https://gitlab.yc345.tv/backend/cursorkit.git，按 Agent Plugins 1.0 加载 agent-plugins/backend/，安装 backend 插件。
```

这样就够了。

本仓维护时若要拷到其他位置再打包：

```bash
python3 packaging/cli.py pack --agent agent-plugins --plugin backend
# 默认仍是 agent-plugins/backend/
# 拷到别处：--output /path/to/backend
```

### Codex

Codex 没有单独的 `codex-plugins/`。只使用 Claude Code 插件兼容方式：加载仓库根 `.claude-plugin/marketplace.json`，安装 `claude-plugins/<name>/`。规则由插件 hooks 注入，语义与 Claude Code 一节相同。

```bash
codex plugin marketplace add https://gitlab.yc345.tv/backend/cursorkit.git
codex plugin add backend@onions-plugins
```

跟 Agent 说：

```text
执行 codex plugin marketplace add https://gitlab.yc345.tv/backend/cursorkit.git，再执行 codex plugin add backend@onions-plugins，安装 backend 插件。
```

这样就够了。

本仓调试可改用本地路径：`codex plugin marketplace add .`。

更多投影差异与维护约束见 [`docs/multi-agent-plugins.md`](docs/multi-agent-plugins.md)。

## 当前插件

| 插件 ID | 说明 |
| --- | --- |
| **common** | 通用：`rules`（如文档语言规范）、`commands`（如 `/cr`）、`skills`（本地 AI 代码审查、飞书需求分支等） |
| **backend** | 后端：`rules`（Go、HTTP、数据库、工程约定、安全合规等） |
| **frontend** | 前端安全与规范（同步自 ai-guardrails）：`skills`（fe-security、技术选型守卫、页面体验审查、工程化标准、性能优化）+ `rules`（commit、fe-engineering-\*、性能优化触发规则） |
| **fe-figma-flow** | 前端 Figma 还原工作流（同步自 ai-guardrails）：figma-read、img CDN 处理、响应式布局分析与实现、design-tokens，内置 Figma/CDN/DevTools `mcp.json` |
| **fe-onion-stack** | 前端洋葱内部技术栈（同步自 ai-guardrails）：onion-ui、onion-utils、洋葱视频、API 层规范 |
| **fe-specflow** | 前端 Specflow：OpenSpec + Superpowers 编排，`/fe-sdd`、pull-spec、e2e-verify 等 |
| **be-specflow** | 后端 Specflow：同上后端视角，`/be-sdd`、前端契约/QA spec 拉取、交叉验证与归档 |
| **workspace-specflow** | Workspace 多角色协作：PRD / 产品 spec / 测试 spec / Case Flow |
| **go-cutover-suite** | Go 路由切换工作流：批次调度、网关追踪、APISIX 发现等 |
| **onion-sdd** | 通用 Onion SDD：Tier 分级、OpenSpec、Trellis adapter、验收门禁 |

## 与 ai-guardrails 的同步

`frontend`、`fe-figma-flow`、`fe-onion-stack` 三个插件的内容**同步自 [ai-guardrails](https://gitlab.yc345.tv/) 仓库**（source of truth），请勿在本仓库手改这些插件的 `skills/`、`rules/`、`mcp.json`，改动请提交到 ai-guardrails 后重新同步：

```bash
# 默认源为本地 ../ai-guardrails，可用 --source 指定路径
node scripts/sync-guardrails.mjs
node scripts/validate-template.mjs
```

每个同步插件根目录的 `.sync-meta.json` 记录了内容源版本、commit 与同步时间。内容到插件的映射表维护在 `scripts/sync-guardrails.mjs` 的 `PLUGIN_MAPPING` 中。

### CI 发版联动

ai-guardrails 打仓库级 tag `vX.Y.Z` 发版时，其 CI 会通过 trigger token 调起本仓库的 `sync-guardrails` 流水线（见 `.gitlab-ci.yml` 与 `scripts/ci-sync-guardrails.sh`）：自动拉取对应 tag 内容、运行同步与校验，有变更则推 `sync/ai-guardrails-*` 分支并创建 MR。也支持定时任务与 Web 手动触发兜底。

启用前需配置：

- cursorkit：CI 变量 `SYNC_GITLAB_TOKEN`（ai-guardrails read_repository + cursorkit write_repository/api），并在 Settings → CI/CD 创建 Pipeline trigger token；
- ai-guardrails：CI 变量 `CURSORKIT_TRIGGER_TOKEN`（填上一步的 trigger token）。

## Reviewer
