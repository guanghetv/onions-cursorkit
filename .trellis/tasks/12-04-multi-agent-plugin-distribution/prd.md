# 多 Agent 全量插件分发

## Goal

以 Cursor `plugins/` 为唯一业务源，为 Claude Code、Codex、Pi、OpenCode、Gemini 生成可安装的全量插件分发，且不污染 Cursor marketplace。

## Background

cursorkit 已有 Cursor marketplace（10 插件）与 Codex 单插件（`workspace-specflow`）打包先例。Claude / Pi / OpenCode / Gemini 尚无分发树。本期用共享 `packaging/` 投影全部 marketplace 插件到五端。

## 已确认决策

| 决策点 | 结论 | 来源 |
|--------|------|------|
| 流程 | 本任务走 SDD（OpenSpec + Trellis 父/子任务） | 用户确认 |
| 插件范围 | marketplace.json 全部 10 个插件 | 用户确认 |
| Agent 范围 | Claude Code、Codex、Pi、OpenCode、Gemini | 用户确认 B+opencode,gemini |
| 源真相 | 业务正文只在 `plugins/<name>/`；各端只做投影与适配 | 计划确认 |
| 不做 | 数字员工 spec-kit/compose；不改 Trellis 源码；非 Cursor 包不进 Cursor marketplace | 计划确认 |

## Requirements

- R1: 提供共享 `packaging/`：`sync | check | pack [--agent] [--plugin]`，以 marketplace 为输入。
- R2: 五端各有独立产出根，且不得注册进 `.cursor-plugin/marketplace.json`。
- R3: 源 skill/commands/rules 等变更未 sync 时 check 失败。
- R4: Codex 保留 ZIP 与现有 `workspace-specflow` adapter skill；其余插件可无 adapter。
- R5: Gemini commands 由 Markdown 机械转为 TOML；失败则 check 失败。
- R6: 文档说明构建、安装、与 Cursor 并存；CI 接入 `packaging check --all`。

## Acceptance Criteria

- [x] 10 插件 × 5 端 `check` 通过
- [x] 指定端可 `pack` 产出自包含目录或 ZIP
- [x] 改源未 sync 则锁检测失败
- [x] Cursor marketplace 行为不变
- [x] 各端 README/总文档可指导本地路径安装（真实 CLI 冒烟可带债）

## Out of Scope

- 数字员工 `specs/` + `compose-spec` 构建
- 其它 Agent（Copilot 等）
- 修改 Trellis 运行时
