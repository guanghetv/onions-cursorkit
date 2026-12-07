# opencode-plugins

> 生成物，已入库。**禁止手改。** 规范只改 `plugins/`，然后 `python3 packaging/cli.py sync --agent opencode`。见仓库根 `AGENTS.md`。

OpenCode 插件目录，由 `plugins/` 投影生成。`skills/` 只镜像源 skills，`commands/` 只镜像源 commands。有 rules 时写出 `plugins/onion-rules/`，并由同目录 `opencode.json` 的 `plugins` 引用：`alwaysApply: true` 进入每次 context；其余规则在 `read` / `edit` / `write` 命中 `globs` 时注入。

## 构建

```bash
python3 packaging/cli.py sync --agent opencode --all
python3 packaging/cli.py check --agent opencode --all
```

## 安装

在项目 `opencode.json` 中引用：

```json
{
  "plugins": ["./opencode-plugins/<name>/plugins/onion-rules"],
  "skills": ["./opencode-plugins/<name>/skills"]
}
```
