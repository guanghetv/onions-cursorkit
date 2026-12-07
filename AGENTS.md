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

本仓库只通过插件市场分发，不提供把 rules/skills/commands 拷进目标项目的安装脚本。

业务正文只有一份：`plugins/<name>/`。Claude / Pi / OpenCode / Gemini / Agent Plugins 的目录是投影生成物，已提交进仓库，但**禁止手改**。

**Codex 不单独投影**：可加载 `agent-plugins/<name>/`（[Agent Plugins 1.0](https://agent-plugins.org/specification)），也可导入根级 `.claude-plugin/marketplace.json`。

| 可以改 | 禁止手改（只由 packaging 生成） |
|--------|--------------------------------|
| `plugins/**` | `claude-plugins/**` |
| `packaging/**`（投影规则） | `pi-plugins/**` |
| `.cursor-plugin/marketplace.json`（Cursor 市场条目） | `opencode-plugins/**` |
| | `gemini-plugins/**` |
| | `agent-plugins/**` |
| | `.claude-plugin/marketplace.json`（由 sync 重写） |

改完 `plugins/` 后必须：

```bash
python3 packaging/cli.py sync --plugin <name>
python3 packaging/cli.py check --plugin <name>
```

全量：`python3 packaging/cli.py sync --all && python3 packaging/cli.py check --all`。

端差异（Claude / Gemini hooks、OpenCode `plugins/onion-rules`、Pi `extensions/onion-rules.js`、Agent Plugins rules→skills、MCP `type`、Gemini TOML、Agent Plugins 1.0 清单）只写在 `packaging/adapters/`，不要在生成目录里打补丁。

详见 [docs/multi-agent-plugins.md](docs/multi-agent-plugins.md)。
