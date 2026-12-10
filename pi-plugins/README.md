# pi-plugins

> 生成物，已入库。**禁止手改。** 规范只改 `plugins/`，然后 `python3 packaging/cli.py sync --agent pi`。见仓库根 `AGENTS.md`。

Pi packages projected from `plugins/` via `packaging/cli.py`。每个子目录含 `package.json`（`keywords` 含 `pi-package`）与 `skills/`；Cursor commands 投影为 `prompts/`。规则与其他内容一样在 `skills/`，不投影 extensions。

## 构建

```bash
python3 packaging/cli.py sync --agent pi --all
python3 packaging/cli.py check --agent pi --all
```

## 安装

```bash
pi install ./pi-plugins/<name>
```
