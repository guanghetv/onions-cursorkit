# gemini-plugins

> 生成物，已入库。**禁止手改。** 规范只改 `plugins/`，然后 `python3 packaging/cli.py sync --agent gemini`。见仓库根 `AGENTS.md`。

Gemini CLI extensions projected from `plugins/`。含 `gemini-extension.json`；Cursor commands 转换为 `commands/*.toml`。规则与其他内容一样在 `skills/`，不投影 hooks。

## 构建

```bash
python3 packaging/cli.py sync --agent gemini --all
python3 packaging/cli.py check --agent gemini --all
```

## 安装

```bash
gemini extensions install ./gemini-plugins/<name>
```
