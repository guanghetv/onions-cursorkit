# gemini-opencode-pi-rules

Gemini、OpenCode、Pi 的 skills 只镜像源 skills，rules 走各端官方入口。

## ADDED Requirements

### Requirement: 三端 skills 只镜像源 skills

Gemini、OpenCode、Pi 的 `skills/` 目录名 MUST 只来自 `plugins/<name>/skills/`。Cursor rules MUST NOT 出现在这些 `skills/` 中。

#### Scenario: backend 规则不再成为 skill

- **WHEN** 分别对 backend 执行 Pi、Gemini、OpenCode sync
- **THEN** 三端都有 `skills/backend-rule-eval/SKILL.md`
- **AND** 三端都没有 `skills/go-coding-style`

### Requirement: commands 保持官方形态

Gemini commands MUST 仍是 `commands/*.toml` 且含 `prompt`。OpenCode commands MUST 仍是 `commands/*.md`。Pi commands MUST 仍是 `prompts/*.md`。

#### Scenario: onion-sdd 命令仍在

- **WHEN** 对 onion-sdd 执行三端 sync
- **THEN** Gemini 存在 `commands/onsf-plan.toml`
- **AND** OpenCode 存在 `commands/onsf-plan.md`
- **AND** Pi 存在 `prompts/onsf-plan.md`

### Requirement: Gemini 用 GEMINI.md 引入规则文件

有 rules 时，系统 MUST 写出 `rules/<stem>.md` 与 `GEMINI.md`，并为 `gemini-extension.json` 设置 `contextFileName` 为 `GEMINI.md`。`GEMINI.md` MUST 含 `@./rules/<stem>.md`。`alwaysApply: true` 的规则文件 MUST NOT 含 `paths` 注释。其余规则 MUST 在正文前包含 `<!-- paths: ... -->`，列出全部 globs。正文 MUST 为源 frontmatter 之后的正文。

#### Scenario: 带 globs 的规则

- **WHEN** 同步 backend 的 `go-coding-style`
- **THEN** `gemini-plugins/backend/rules/go-coding-style.md` 含 `<!-- paths: **/*.go -->`
- **AND** `GEMINI.md` 含 `@./rules/go-coding-style.md`

#### Scenario: 始终生效的规则

- **WHEN** 同步 frontend 的 `commit-rule`
- **THEN** `gemini-plugins/frontend/rules/commit-rule.md` 不以 `<!-- paths:` 开头

### Requirement: OpenCode 用 instructions 加载规则文件

有 rules 时，系统 MUST 写出同样格式的 `rules/<stem>.md`，并在 `opencode.json` 中设置 `instructions` 为 `["rules/*.md"]`。

#### Scenario: backend 规则可被 instructions 引用

- **WHEN** 同步 backend
- **THEN** `opencode-plugins/backend/opencode.json` 的 `instructions` 为 `["rules/*.md"]`
- **AND** `rules/go-coding-style.md` 含 `<!-- paths: **/*.go -->`
- **AND** `rules/security-compliance.md` 不含 `paths`

### Requirement: Pi 用 Extension 按 Cursor 条件注入规则

有 rules 时，系统 MUST 写入 `extensions/onion-rules.js` 与 `rules/<id>.md`，并在 `package.json` 的 `pi.extensions` 声明 `./extensions/onion-rules.js`。MUST NOT 写入 `AGENTS.md` 或 `rules/manifest.json`。`package.json` MUST NOT 新增 rules 字段。`keywords` MUST 仍含 `pi-package`。

`alwaysApply: true` 的规则 MUST 在 `before_agent_start` 追加到 system prompt，且 markdown frontmatter 不含 `globs`。其余规则 MUST 只在会话 `read`、`edit` 或 `write` 的路径命中 `globs` 时注入。

#### Scenario: backend 按 globs 与 alwaysApply 分流

- **WHEN** 同步 backend
- **THEN** `pi-plugins/backend/AGENTS.md` 不存在
- **AND** `rules/go-coding-style.md` 的 frontmatter 含 `alwaysApply: false` 与 `**/*.go`
- **AND** `rules/security-compliance.md` 的 frontmatter 为 `alwaysApply: true`，且不含 `globs`
- **AND** `package.json` 的 `pi.extensions` 为 `["./extensions/onion-rules.js"]`，且没有 `rules` 键

#### Scenario: 始终生效的规则

- **WHEN** 同步 frontend 的 `commit-rule`
- **THEN** `pi-plugins/frontend/rules/commit-rule.md` 的 frontmatter 为 `alwaysApply: true`，且不含 `globs`
- **AND** 正文含 Commit 标题，且不含 `paths`
