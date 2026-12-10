# agent-plugins

> 生成物，已入库。**禁止手改。** 规范只改 `plugins/`，然后 `python3 packaging/cli.py sync --agent agent-plugins`。见仓库根 `AGENTS.md`。

符合 [Agent Plugins 1.0](https://agent-plugins.org/specification)：每个插件根目录是 `plugin.json`，组件只有 `skills/` 与可选 `mcp.json`。
源 `skills/` 原样复制；Cursor `commands/` 投影为 skills。规则已在源端写成 skill，不再从 `rules/` 折入。

```bash
python3 packaging/cli.py pack --agent agent-plugins --plugin <name>
```

Cursor 与 Codex 可直接加载 `agent-plugins/<name>/`。
