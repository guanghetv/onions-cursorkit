# claude-plugin-components

Claude 插件投影把 skills、commands、rules 分到三个目录，rules 使用 Claude Code `.claude/rules` 的 `paths` 格式。

## ADDED Requirements

### Requirement: Claude skills 只镜像源 skills

系统 MUST 把 `plugins/<name>/skills/` 复制到 `claude-plugins/<name>/skills/`。`claude-plugins/<name>/skills/` 下的目录名 MUST 只来自该源目录。Cursor rules MUST NOT 出现在该 `skills/` 中。

#### Scenario: backend 规则不再成为 skill

- **WHEN** 执行 `python3 packaging/cli.py sync --agent claude --plugin backend`
- **THEN** `claude-plugins/backend/skills/backend-rule-eval/SKILL.md` 存在
- **AND** `claude-plugins/backend/skills/go-coding-style` 不存在

### Requirement: Claude commands 只镜像源 commands

系统 MUST 把 `plugins/<name>/commands/*.md` 复制到 `claude-plugins/<name>/commands/*.md`。`plugin.json` MUST NOT 声明 `commands`、`skills` 或 `rules`。

#### Scenario: 清单保持自动发现

- **WHEN** 执行 Claude sync
- **THEN** `claude-plugins/<name>/.claude-plugin/plugin.json` 不含 `rules`、`skills`、`commands` 字段

### Requirement: Cursor rules 投影为 Claude rules

系统 MUST 把 `plugins/<name>/rules/<stem>.mdc` 或 `.md` 写成 `claude-plugins/<name>/.claude/rules/<stem>.md`。插件根 MUST NOT 有 `rules/` 目录。

`alwaysApply` 为 true 时，输出 MUST NOT 含 frontmatter。否则 MUST 把 `globs` 写成只含 `paths` 的 frontmatter：逗号分隔字符串与 YAML 列表都拆成一项一行。正文 MUST 为源文件 frontmatter 之后的正文，不得把 `description` 再写成标题。

#### Scenario: 带 globs 的规则

- **WHEN** 同步 `alwaysApply: false` 且 `globs` 为 `**/*.go` 的 `go-coding-style`
- **THEN** `claude-plugins/backend/.claude/rules/go-coding-style.md` 的 frontmatter 含 `paths` 项 `**/*.go`
- **AND** 正文含源标题，且不含 `alwaysApply` 与 `globs`

#### Scenario: 始终生效的规则

- **WHEN** 同步 `alwaysApply: true` 的 `commit-rule`
- **THEN** `claude-plugins/frontend/.claude/rules/commit-rule.md` 不以 `---` 开头

#### Scenario: 始终生效且带 globs

- **WHEN** 同步 `alwaysApply: true` 且带 `globs` 的 `doc-writing-zh`
- **THEN** `claude-plugins/common/.claude/rules/doc-writing-zh.md` 不含 `paths`

#### Scenario: 生成的 rules 可入库

- **WHEN** sync 写出 `claude-plugins/<name>/.claude/rules/*.md`
- **THEN** 这些文件不被 `.gitignore` 忽略
- **AND** 仓库根 `.claude/` 仍被忽略

### Requirement: 其他端保持 rules 到 skills

Pi、Gemini、OpenCode、Agent Plugins 的 rules 投影 MUST 保持原行为。Pi 与 Gemini MUST 继续把 backend 的 `go-coding-style` 投影为 `skills/go-coding-style/SKILL.md`。
