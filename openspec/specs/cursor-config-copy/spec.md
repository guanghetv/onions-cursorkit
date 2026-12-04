# cursor-config-copy Specification

## Purpose

记录已退役的目录拷贝安装方式。本仓库只通过插件市场分发。

## Requirements

### Requirement: 不再提供目录拷贝安装

系统不再提供把 commands、rules、skills 拷贝到目标项目 `.cursor/` 的安装脚本。

#### Scenario: 安装入口

- **WHEN** 使用者需要本仓库的规范或技能
- **THEN** 通过 Cursor / Claude / Codex / Pi / OpenCode / Gemini 的插件市场安装对应插件
- **AND** 仓库中不存在 `install/cursor`
