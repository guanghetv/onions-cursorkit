# CursorKit

维护洋葱私有插件市场 **`onions-plugins`**：业务正文在 `plugins/`，由 Cursor / Claude Code 等端的 marketplace 聚合为可安装包；分发只走插件市场。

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

推荐组合与 Cursor 相同，例如 Common + Backend / Frontend；各端装的是同一套能力的投影包。

### Cursor

**Settings** → **Plugins** → **onions-plugins** → 选择插件 → **Add to Cursor**

- **后端 / 全栈**：Common + Backend  
- **仅通用能力**：Common  
- **前端规范 / 安全**：Common + Frontend  
- **Figma 还原**：fe-figma-flow（可叠加 fe-onion-stack）  
- **洋葱前端栈**：fe-onion-stack  
- **Spec-Driven**：fe-specflow / be-specflow；工作区协作：workspace-specflow；通用 SDD：onion-sdd  

### Claude Code

根目录 `.claude-plugin/marketplace.json` 与 `.cursor-plugin` 平行。把本仓库加为 Claude marketplace 后安装插件；本地调试可直接加载插件目录：

```bash
claude plugin validate ./claude-plugins/<name>
claude --plugin-dir ./claude-plugins/<name>
# 一次加载多个：
claude --plugin-dir ./claude-plugins
```

### Agent Plugins（Cursor / Codex）

`pack` 产出符合 [Agent Plugins 1.0](https://agent-plugins.org/specification) 的目录包（不是 ZIP）。v1 只携带 skills 与 MCP；Cursor 的 `rules/`、`commands/` 会投影进 `skills/`。

```bash
python3 packaging/cli.py sync --agent agent-plugins --plugin <name>
python3 packaging/cli.py pack --agent agent-plugins --plugin <name>
# 默认目录：agent-plugins/<name>/
# 拷到别处：--output /path/to/<name>
```

Cursor 与 Codex 加载 `agent-plugins/<name>/`（根上 `plugin.json`）。Codex 企业端仍可 Import 根级 `.claude-plugin/marketplace.json`，见 [plugin-management](https://learn.chatgpt.com/zh-Hans/docs/enterprise/plugin-management)。

### Pi

```bash
pi install ./pi-plugins/<name>
```

### OpenCode

在项目 `opencode.json` 中引用本地插件目录：

```json
{
  "plugins": ["./opencode-plugins/<name>"]
}
```

路径相对该配置文件所在目录；也可写本仓库的绝对路径。

### Gemini CLI

```bash
gemini extensions install ./gemini-plugins/<name>
```

更多端差异与维护约束见 [`docs/multi-agent-plugins.md`](docs/multi-agent-plugins.md)。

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
