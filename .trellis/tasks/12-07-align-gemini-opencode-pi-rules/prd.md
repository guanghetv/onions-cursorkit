# Gemini、OpenCode、Pi 官方 rules 投影

## Goal

按 OpenSpec `openspec/changes/align-gemini-opencode-pi-rules` 完成三端投影。正文以该 change 为准。

## Requirements

- skills 只镜像源 skills
- Gemini rules 进入 `GEMINI.md` 与 `rules/*.md`
- OpenCode rules 进入 `rules/*.md`，并由 `opencode.json` 的 `instructions` 引用
- Pi rules 进入 `AGENTS.md`
- commands 保持各端官方形态

## Acceptance Criteria

- [x] 单测通过
- [x] 三端 `sync` 与 `check --all` 通过
- [x] `go-coding-style` 带 paths 注释，`commit-rule` 不带
