# Claude rules 投影到 .claude/rules

## Goal

按 OpenSpec `openspec/changes/align-claude-rules-layout` 完成 Claude 三路投影。正文以该 change 为准，这里只留任务摘要。

## Requirements

- `skills/` 只镜像 `plugins/<name>/skills/`
- `commands/` 只镜像 `plugins/<name>/commands/`
- rules 落到 `claude-plugins/<name>/.claude/rules/<stem>.md`
- `alwaysApply: true` 不写 frontmatter；其余 `globs` 写成 `paths`
- Pi / Gemini / OpenCode / Agent Plugins 仍把 rules 投影成 skills

## Acceptance Criteria

- [x] `python3 -m unittest packaging.tests.test_packaging -v` 通过
- [x] `python3 packaging/cli.py sync --agent claude --all` 与 `check --agent claude --all` 通过
- [x] `go-coding-style.md` 含 `paths`，`commit-rule.md` 无 frontmatter
