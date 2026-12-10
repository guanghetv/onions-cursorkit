<!-- TRELLIS:START -->
# Trellis Instructions

These instructions are for AI assistants working in this project.

This project is managed by Trellis. The working knowledge you need lives under `.trellis/`:

- `.trellis/workflow.md` — development phases, when to create tasks, skill routing
- `.trellis/spec/` — package- and layer-scoped coding guidelines (read before writing code in a given layer)
- `.trellis/workspace/` — per-developer journals and session traces
- `.trellis/tasks/` — active and archived tasks (PRDs, research, jsonl context)

If a Trellis command is available on your platform (e.g. `/trellis:finish-work`, `/trellis:continue`), prefer it over manual steps. Not every platform exposes every command.

If you're using Codex or another agent-capable tool, additional project-scoped helpers may live in:
- `.agents/skills/` — reusable Trellis skills
- `.codex/agents/` — optional custom subagents

Managed by Trellis. Edits outside this block are preserved; edits inside may be overwritten by a future `trellis update`.

<!-- TRELLIS:END -->

# 多 Agent 插件：单源 + 生成物入库

本仓库以插件市场分发完整插件（skills、Cursor 生成的 rules、commands、MCP）。另外可用通用 skill 安装：

```bash
npx skills add https://gitlab.yc345.tv/backend/cursorkit.git --skill <name>
```

`npx skills add` 只得到按需 skill，没有 Cursor `alwaysApply`。Cursor marketplace 安装后由生成的 `rules/*.mdc` 常驻注入。Claude / Pi / Gemini / OpenCode / Agent Plugins 只分发 skills，不再用 hooks 注入规则。不提供自写的「拷进目标项目」安装器。

业务正文在 `plugins/<name>/skills/`（以及 `commands/`、`mcp.json`）。带 `alwaysApply`、`globs` 或 `ruleBody` 的 skill 由 `packaging sync` 生成 `plugins/**/rules/*.mdc` 与根目录 `skills.sh.json`。Claude / Pi / OpenCode / Gemini / Agent Plugins 的投影目录已提交进仓库，但**禁止手改**。

**Codex 不单独投影**：可加载 `agent-plugins/<name>/`（[Agent Plugins 1.0](https://agent-plugins.org/specification)），也可导入根级 `.claude-plugin/marketplace.json`。

| 可以改 | 禁止手改（只由 packaging 生成） |
|--------|--------------------------------|
| `plugins/**/skills/**`、`commands/`、`mcp.json`、各插件 `.cursor-plugin/` | `plugins/**/rules/*.mdc` |
| `packaging/**`（投影规则） | `skills.sh.json` |
| `.cursor-plugin/marketplace.json`（Cursor 市场条目） | `claude-plugins/**`、`pi-plugins/**`、`opencode-plugins/**`、`gemini-plugins/**`、`agent-plugins/**` |
| | `.claude-plugin/marketplace.json`（由 sync 重写） |

改完 skill / command / mcp 后必须：

```bash
python3 packaging/cli.py sync --plugin <name>
python3 packaging/cli.py check --plugin <name>
```

全量：`python3 packaging/cli.py sync --all && python3 packaging/cli.py check --all`。

端差异（commands 格式、MCP `type`、Gemini TOML、Agent Plugins 把 commands 折成 skills、Agent Plugins 1.0 清单）只写在 `packaging/adapters/`，不要在生成目录里打补丁。规则已在源端写成 skill。各端只复制 skills，不再投影 hooks。

详见 [docs/multi-agent-plugins.md](docs/multi-agent-plugins.md)。
