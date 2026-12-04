# packaging

将 Cursor `plugins/` 投影到 Claude Code / Pi / OpenCode / Gemini，并打包 Agent Plugins 1.0（`agent-plugins/`）。

**Codex** 加载 `agent-plugins/<name>/`，也可导入根级 `.claude-plugin/marketplace.json`。

**生成物入库，但不是第二源。** Agent 只改 `plugins/` 与本目录的 adapter；不要手改 `claude-plugins/`、`pi-plugins/`、`opencode-plugins/`、`gemini-plugins/`、`agent-plugins/`、`packaging/locks/` 或根目录 `.claude-plugin/marketplace.json`。源锁在 `packaging/locks/<agent>/<plugin>.json`。改源后：

```bash
python3 packaging/cli.py sync --plugin <name>
python3 packaging/cli.py check --plugin <name>
```

全量：

```bash
python3 packaging/cli.py sync --all
python3 packaging/cli.py check --all
python3 packaging/cli.py pack --agent agent-plugins --plugin <name>
```

详见仓库根 `AGENTS.md` 与 [docs/multi-agent-plugins.md](../docs/multi-agent-plugins.md)。
