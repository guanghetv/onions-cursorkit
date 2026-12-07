# Tasks

- [x] 确认 Tier 1 与官方入口
- [x] 写入 proposal/spec/tasks
- [x] 补失败测试
- [x] 实现 Gemini、OpenCode、Pi adapter 与校验
- [x] 更新投影文档
- [x] 单测
- [x] 三端 sync 与 check
- [x] 抽样 go-coding-style 与 commit-rule

## 验证记录

- 2026-12-07：`python3 -m unittest packaging.tests.test_packaging -v`，15 tests OK。
- 2026-12-07：`sync` 与 `check --agent gemini|opencode|pi --all` 均为 ok。
- 抽样：`gemini-plugins/backend/rules/go-coding-style.md` 以 `<!-- paths: **/*.go -->` 开头；`gemini-plugins/frontend/rules/commit-rule.md` 以 `# Commit 信息规范` 开头；`opencode-plugins/backend/opencode.json` 的 `instructions` 为 `["rules/*.md"]`；`pi-plugins/backend/AGENTS.md` 含 paths 注释。三端都没有 `skills/go-coding-style`，`skills/backend-rule-eval` 仍在。Agent Plugins 的 `skills/go-coding-style` 仍在。
