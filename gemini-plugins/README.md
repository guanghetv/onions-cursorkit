# gemini-plugins

> 生成物，已入库。**禁止手改。** 规范只改 `plugins/`，然后 `python3 packaging/cli.py sync --agent gemini`。见仓库根 `AGENTS.md`。

Gemini CLI extensions projected from `plugins/`。含 `gemini-extension.json`；Cursor commands 转换为 `commands/*.toml`。`skills/` 只镜像源 skills。有 rules 的扩展通过 `hooks/hooks.json` 加载 `scripts/onion-rules.js`：`alwaysApply: true` 在 `SessionStart` 注入，其余规则在 `read_file` / `write_file` / `replace` 命中 `globs` 时注入。

## 构建

```bash
python3 packaging/cli.py sync --agent gemini --all
python3 packaging/cli.py check --agent gemini --all
```

## 安装

```bash
gemini extensions install ./gemini-plugins/<name>
```
