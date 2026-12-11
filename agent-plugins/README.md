# agent-plugins

> 生成物，已入库。**禁止手改。** 规范只改 `plugins/`，然后 `python3 packaging/cli.py sync --agent agent-plugins`。见仓库根 `AGENTS.md`。

符合 [Agent Plugins 1.0](https://agent-plugins.org/specification)：清单字段以 `skills/` 与可选 `mcp.json` 为主；另保留 `references/` 等，以便技能内相对路径在 Codex 中可解析。
Cursor `rules/` 与 `commands/` 投影为 skills。

```bash
python3 packaging/cli.py pack --agent agent-plugins --plugin <name>
```

Cursor 与 Codex 可直接加载 `agent-plugins/<name>/`；企业端也可 Import 根级 `.claude-plugin/marketplace.json`（`claude-plugins/`）。
