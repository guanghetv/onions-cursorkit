# pi-plugins

> 生成物，已入库。**禁止手改。** 规范只改 `plugins/`，然后 `python3 packaging/cli.py sync --agent pi`。见仓库根 `AGENTS.md`。

Pi packages projected from `plugins/` via `packaging/cli.py`。每个子目录含 `package.json`（`keywords` 含 `pi-package`）与 `skills/`；Cursor commands 投影为 `prompts/`。`skills/` 只镜像源 skills。有 rules 的包通过 `pi.extensions` 加载 `extensions/onion-rules.js`：`alwaysApply: true` 在每次 `before_agent_start` 写入 system prompt，其余规则在 `read` / `edit` / `write` 命中 `globs` 时注入。

## 构建

```bash
python3 packaging/cli.py sync --agent pi --all
python3 packaging/cli.py check --agent pi --all
```

## 安装

```bash
pi install ./pi-plugins/<name>
```
