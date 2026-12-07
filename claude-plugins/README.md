# claude-plugins

> 生成物，已入库。**禁止手改。** 规范只改 `plugins/`，然后 `python3 packaging/cli.py sync --agent claude`。见仓库根 `AGENTS.md`。

由 `packaging/cli.py` 从 `plugins/` 投影，符合 [Claude Code 插件规范](https://code.claude.com/docs/zh-CN/plugins/create)。

## 与 Cursor 平行的 marketplace（对齐 cursor/plugins）

仓库根同时有：

- `.cursor-plugin/marketplace.json` → `plugins/<name>/`
- `.claude-plugin/marketplace.json` → `claude-plugins/<name>/`

每个 Claude 插件根含 `.claude-plugin/plugin.json` + `skills/` / `commands/` / `hooks/` / `.mcp.json`。`skills/` 只镜像源 skills，`commands/` 只镜像源 commands。Cursor `rules/*.mdc` 投影为 `rules/*.md`，由 `hooks/hooks.json` + `scripts/onion-rules.js` 注入：`alwaysApply: true` 在 `SessionStart` 进入上下文，其余规则在 `Read` / `Edit` / `Write` / `Bash` 命中 `globs` 时注入。插件启用后即可分发，不必再拷 `.claude/rules`。

## 校验 / 加载

```bash
claude plugin validate ./claude-plugins/<name>
claude --plugin-dir ./claude-plugins/<name>
python3 packaging/cli.py check --agent claude --all
```
