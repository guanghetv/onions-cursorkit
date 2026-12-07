# plugin-package-layout Specification

## Purpose

让各端可安装目录只保留该端规范要求的文件，并把 Cursor rules 带到没有 rules 组件的客户端。

## Requirements

### Requirement: 源锁不进入插件包

系统 MUST 把源锁写在 `packaging/locks/<agent>/<plugin>.json`。任一投影目录 MUST NOT 包含 `source-lock.json`。

#### Scenario: sync 后包内无源锁

- **WHEN** 维护者执行 `python3 packaging/cli.py sync --agent claude --plugin backend`
- **THEN** `packaging/locks/claude/backend.json` 存在且与当前源 hash 一致
- **AND** `claude-plugins/backend/source-lock.json` 不存在

#### Scenario: 包内残留源锁失败

- **WHEN** 某投影目录仍有 `source-lock.json` 且执行 check
- **THEN** check MUST 失败并指出该文件

### Requirement: Pi 与 Gemini 投影 rules

Pi 与 Gemini MUST 把 `plugins/<name>/rules/` 下的 `.mdc` / `.md` 投影为 `skills/<规则名>/SKILL.md`。目录名与 skill frontmatter `name` 相同。若与已有 skill 目录冲突，使用 `rule-<规则名>`。

#### Scenario: backend 规则出现在 Pi

- **WHEN** 执行 `sync --agent pi --plugin backend`
- **THEN** `pi-plugins/backend/skills/go-coding-style/SKILL.md` 存在
- **AND** 其 frontmatter `name` 为 `go-coding-style`

#### Scenario: backend 规则出现在 Gemini

- **WHEN** 执行 `sync --agent gemini --plugin backend`
- **THEN** `gemini-plugins/backend/skills/go-coding-style/SKILL.md` 存在

### Requirement: 单一 Claude marketplace

系统 MUST 只在仓库根写入 `.claude-plugin/marketplace.json`。MUST NOT 写入 `claude-plugins/.claude-plugin/marketplace.json`。

#### Scenario: sync 后无镜像

- **WHEN** 执行 Claude sync
- **THEN** 仓库根 `.claude-plugin/marketplace.json` 的插件 `source` 仍为 `./claude-plugins/<name>`
- **AND** `claude-plugins/.claude-plugin/marketplace.json` 不存在

### Requirement: 目录对照与无引用资源

README MUST 说明 `plugins/`、`.cursor-plugin/`、`.cursor/`、`.agents/`、`agent-plugins/<name>/` 的区别。仓库根 `assets/` 中未被清单或文档引用的图片 MUST 不保留。

#### Scenario: 根目录 assets 不存在

- **WHEN** 本变更落地
- **THEN** 仓库根不存在 `assets/design.png`
