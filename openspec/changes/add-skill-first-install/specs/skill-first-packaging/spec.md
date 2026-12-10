## ADDED Requirements

### Requirement: Skill frontmatter is the source of generated Cursor rules

带 `alwaysApply`、`globs` 或 `ruleBody` 的 `SKILL.md` MUST 作为唯一手改正文。`packaging sync` MUST 在对应插件目录写出 `rules/<name>.mdc`，文件头注释标明来源并禁止手改。未带上述字段的 skill MUST NOT 生成 rule。

#### Scenario: Sync writes rule from skill

- **WHEN** `plugins/common/skills/doc-writing-zh/SKILL.md` 含 `alwaysApply: true` 与 `globs: "**/*.md"`
- **THEN** `sync` 写出 `plugins/common/rules/doc-writing-zh.mdc`，保留相同 `description`、`alwaysApply`、`globs`，正文为 skill 去掉 frontmatter 后的正文

#### Scenario: ruleBody limits generated body

- **WHEN** skill frontmatter 含 `ruleBody: references/always.md`
- **THEN** 生成的 `.mdc` 正文 MUST 等于该相对路径文件内容，MUST NOT 包含整份工作流 skill 正文

### Requirement: Check fails on drift without rewriting files

`packaging check` MUST 在生成物与 skill 不一致、缺必填字段、`globs` 类型非法、`ruleBody` 缺文件、有 rule-skill 无 `.mdc`、有 `.mdc` 无生成来源时失败，且 MUST NOT 自动改文件。

#### Scenario: Hand-edited mdc fails check

- **WHEN** 已生成的 `.mdc` 被手工改动正文或 frontmatter
- **THEN** `check` 返回非零并指出该文件与 skill 不一致

### Requirement: skills.sh.json covers all plugin skill containers

`sync` MUST 重写仓库根 `skills.sh.json`，`paths` MUST 包含每个实际存在的 `plugins/**/skills` 目录（含 `native/<平台>/skills`），且形式为以 `./` 开头的相对路径。每个 `SKILL.md` MUST 落在某个 path 之下。

#### Scenario: Sync rewrites discovery paths

- **WHEN** 仓库存在 `plugins/backend/skills` 与 `plugins/native/Android/skills`
- **THEN** `skills.sh.json` 的 `paths` 含 `./plugins/backend/skills` 与 `./plugins/native/Android/skills`

### Requirement: Agent Plugins must not project rules into skills

Agent Plugins sync MUST 只复制源 `skills/`（并仍可将 `commands/` 折成 skills），MUST NOT 再把 `rules/*.mdc` 折成 skills。

#### Scenario: Backend sync has no rule-folded skill

- **WHEN** 对 `backend` 执行 Agent Plugins `sync`
- **THEN** 目标目录 MUST NOT 出现仅由 rule 折出的 skill（例如额外的 `rule-security-compliance`），且源 skills 仍在
