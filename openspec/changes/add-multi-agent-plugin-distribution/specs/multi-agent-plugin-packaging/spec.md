# multi-agent-plugin-packaging Specification

## Purpose

以 Cursor marketplace 插件为源，为 Claude Code、Pi、OpenCode、Gemini 生成隔离、可校验、可打包的分发产物。Codex 复用 Claude 投影（`.claude-plugin` marketplace / plugin）。

## Requirements

### Requirement: 共享打包入口

系统 MUST 提供仓库级 `packaging` CLI，支持 `sync`、`check`、`pack`，并接受 `--agent` 与 `--plugin` 过滤；未指定时覆盖 marketplace 全部插件与全部支持端（claude / pi / opencode / gemini）。

#### Scenario: 全量校验

- **WHEN** 维护者执行 `python3 packaging/cli.py check --all`
- **THEN** 对每个 marketplace 插件与每个支持端执行源锁与结构校验
- **AND** 任一项失败则以非 0 退出并打印错误

#### Scenario: 选择性同步

- **WHEN** 维护者执行 `sync --agent claude --plugin onion-sdd`
- **THEN** 仅更新 Claude 端 `onion-sdd` 的物化内容与源锁

### Requirement: 单一源与漂移检测

系统 MUST 以 `plugins/<name>/` 下 skills、commands、rules、scripts、references 与 mcp 配置（若存在）为正文源，并通过 `packaging/locks/<agent>/<plugin>.json` 检测漂移。插件包内不得放置 `source-lock.json`。

#### Scenario: 源漂移失败

- **WHEN** 源文件变更且未执行 sync
- **THEN** check MUST 失败并指出漂移摘要

### Requirement: Cursor 隔离

系统 MUST 保证非 Cursor 分发树不进入 `.cursor-plugin/marketplace.json`，且各端物化包不含 `.cursor-plugin/plugin.json`。

#### Scenario: marketplace 隔离

- **WHEN** 执行 check
- **THEN** 若 Cursor marketplace 的 source 含 `claude-plugins`、`codex-plugins`、`pi-plugins`、`opencode-plugins` 或 `gemini-plugins` 则失败

### Requirement: 四端投影形态

系统 MUST 按端生成合法清单与组件：

- Claude：`.claude-plugin/plugin.json`，根级 marketplace；投影 skills/commands/rules→skills/scripts/references；mcp → `.mcp.json`
- Pi：`package.json` 含 `pi-package` keyword 与 `pi.skills`；commands → prompts
- OpenCode：插件目录含 skills 与 commands
- Gemini：`gemini-extension.json`；commands → TOML；转换失败则 check 失败

#### Scenario: Gemini 命令转换失败

- **WHEN** 某 Cursor command Markdown 无法解析为 TOML prompt
- **THEN** check MUST 失败，且不得静默丢弃该命令

### Requirement: Codex 复用 Claude

系统 MUST NOT 维护独立的 `codex-plugins/` 投影。Codex / ChatGPT Enterprise 通过根级 `.claude-plugin/marketplace.json` 与 `claude-plugins/<name>/` 安装。

#### Scenario: Codex 无独立 agent

- **WHEN** 维护者执行 `python3 packaging/cli.py sync --agent codex`
- **THEN** CLI MUST 以未知 agent 失败
- **AND** 仓库根不存在 `codex-plugins/` 作为分发树
