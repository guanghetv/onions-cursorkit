# CursorKit

洋葱私有插件市场 **`onions-plugins`**。远端仓库：

```text
https://gitlab.yc345.tv/backend/cursorkit
```

业务正文在 `plugins/<name>/skills/`（以及 `commands/`、`mcp.json`）。带 `alwaysApply` / `globs` / `ruleBody` 的 skill 经 `packaging sync` 生成 `rules/*.mdc` 与根目录 `skills.sh.json`。投影目录入库，禁止手改。安装优先走上述远端仓库；本仓检出只用于维护或本地调试。

各端装到的内容：

| 端 | 目录 | skills | commands | rules |
| --- | --- | --- | --- | --- |
| Cursor | `plugins/<name>/` | `skills/` | `commands/` | 由 skill 生成的 `rules/*.mdc` |
| Claude Code | `claude-plugins/<name>/` | `skills/` | `commands/*.md` | 源 skills，不投影 hooks |
| Gemini CLI | `gemini-plugins/<name>/` | `skills/` | `commands/*.toml` | 源 skills，不投影 hooks |
| OpenCode | `opencode-plugins/<name>/` | `skills/` | `commands/*.md` | 源 skills，不投影 hooks |
| Pi | `pi-plugins/<name>/` | `skills/` | `prompts/*.md` | 源 skills，不投影 hooks |
| Codex | `claude-plugins/<name>/` 或 `agent-plugins/<name>/` | `skills/` | commands 折进 skills（Agent Plugins）或与 Claude 相同 | 源 skills |
| Agent Plugins | `agent-plugins/<name>/` | `skills/`（含源 skills；commands 折入） | 收进 `skills/` | 源 skills |


## 仓库结构

| 路径 | 说明 |
| --- | --- |
| `plugins/<name>/skills/` | 手改正文；规则类 skill 带 `alwaysApply` / `globs` / `ruleBody` |
| `plugins/<name>/rules/` | 由 sync 生成的 Cursor rules，禁止手改 |
| `skills.sh.json` | 由 sync 生成，供 `npx skills add` 发现 skill |
| `.cursor-plugin/marketplace.json` | Cursor 市场清单（`pluginRoot: plugins`） |
| `.cursor/` | 本仓库自己的编辑器配置，不是插件市场 |
| `.agents/` | Trellis 技能，不是 Agent Plugins 包 |
| `.claude-plugin/marketplace.json` | 唯一的 Claude Code 市场清单，指向 `claude-plugins/<name>/` |
| `claude-plugins/` 等 | Claude / Pi / OpenCode / Gemini 投影（入库，禁止手改） |
| `agent-plugins/<name>/` | 一个可安装的 [Agent Plugins 1.0](https://agent-plugins.org/specification) 插件：根上 `plugin.json`，组件是 `skills/` 与可选 `mcp.json` |
| `packaging/` | 投影规则、skill→rule 生成与源锁；改源后须 `sync` / `check` |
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

### 通过SKILL方式

本机已克隆仓库时，可以按目录安装：

```bash
npx skills add ./plugins/backend/skills --all -y
npx skills add ./plugins/common/skills --all -y
```

`--all` 安装来源里的全部 skill。来源是整个 `cursorkit` 仓库时，会连同 `frontend`、`onion-sdd` 等一起装上。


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

安装后加载 `skills/` 与 `commands/`。规则正文在对应 skill 里，由 description 决定是否启用。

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

扩展启用后加载 `skills/` 与 `commands/*.toml`。规则正文在对应 skill 里。

### OpenCode

克隆远端后，在使用方项目的 `opencode.json` 或 `opencode.jsonc` 里挂上 skills。路径相对该配置文件所在目录，也可以写绝对路径。

```bash
git clone https://gitlab.yc345.tv/backend/cursorkit.git
```

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "skills": ["/abs/path/cursorkit/opencode-plugins/backend/skills"]
}
```

跟 Agent 说：

```text
克隆 https://gitlab.yc345.tv/backend/cursorkit.git，在项目 opencode.json 里把 skills 指到 opencode-plugins/backend/skills，安装 backend 插件。
```

这样就够了。

commands 放在 OpenCode 的命令目录。只有源里有 `commands/` 的插件才会投影出这个目录，例如 `common`：

```bash
mkdir -p .opencode/commands
cp /abs/path/cursorkit/opencode-plugins/common/commands/*.md .opencode/commands/
```

规则与其他 skills 一样放在 `skills/`，不再单独挂规则插件。

### Pi

克隆远端后用本地包路径安装。`pi install` 读取 `package.json` 里的 `pi.skills` 与 `pi.prompts`。有 commands 的插件才会写入 `pi.prompts`，例如 `onion-sdd`。规则在 `skills/` 里。个人安装写到 `~/.pi/agent/settings.json`；加 `--local` 则写到当前项目的 `.pi/settings.json`（项目需已信任）。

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

规则 skill 与其他 skill 一样，由 description 决定是否启用。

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

Codex 没有单独的 `codex-plugins/`。只使用 Claude Code 插件兼容方式：加载仓库根 `.claude-plugin/marketplace.json`，安装 `claude-plugins/<name>/`。规则在 `skills/` 里，语义与 Claude Code 一节相同。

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
