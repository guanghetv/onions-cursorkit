# 插件包目录整理

## Why

生成物第二层把源锁和 Claude marketplace 镜像放进了可安装目录，Pi / Gemini 又没有带上 Cursor `rules/`。读目录的人分不清规范文件和内部文件，部分端还缺规则正文。

## What Changes

- 源锁改到 `packaging/locks/<agent>/<plugin>.json`，插件包内不得再有 `source-lock.json`
- Pi、Gemini 将 `rules/` 投影为 `skills/<规则名>/SKILL.md`
- 只保留仓库根 `.claude-plugin/marketplace.json`，删除 `claude-plugins/.claude-plugin/marketplace.json`
- README 补目录对照；`docs/multi-agent-plugins.md` 写明 rules / commands 投影表
- 移除未被引用的仓库根 `assets/`

## Non-goals

- 不重命名 `plugins/`、`*-plugins/`、`.cursor/`、`.agents/`
- 不改变 Cursor 源目录 `plugins/<name>/` 的布局
- OpenCode 继续保留 `rules/` 与 `commands/`，不把它们收成 skills

## Impact

- `packaging/core.py`、`packaging/adapters/{base,claude,pi,gemini}.py`
- 全量 `sync` 后的生成树与 `packaging/locks/`
- `README.md`、`docs/multi-agent-plugins.md`
