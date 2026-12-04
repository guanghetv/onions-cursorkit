# opencode-plugins

> 生成物，已入库。**禁止手改。** 规范只改 `plugins/`，然后 `python3 packaging/cli.py sync --agent opencode`。见仓库根 `AGENTS.md`。

OpenCode 插件目录，由 `plugins/` 投影生成。

## 构建

```bash
python3 packaging/cli.py sync --agent opencode --all
python3 packaging/cli.py check --agent opencode --all
```

## 安装

在项目 `opencode.json` 中引用：

```json
{
  "plugins": ["./opencode-plugins/<name>"]
}
```
