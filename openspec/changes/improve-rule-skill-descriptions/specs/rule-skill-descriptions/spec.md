## ADDED Requirements

### Requirement: Rule-derived skills expose discovery-grade descriptions

从 Cursor rules 迁来的、带 `alwaysApply`、`globs` 或 `ruleBody` 的 skill MUST 在 `description` 中同时写明能力（WHAT）与启用场景（WHEN），并包含可匹配的触发词。描述 MUST 使用第三人称中文；代码标识与专有名词保留英文。

#### Scenario: Security compliance description includes triggers

- **WHEN** 读取 `plugins/backend/skills/security-compliance/SKILL.md` 的 frontmatter
- **THEN** `description` MUST 说明脱敏/加密等能力，并 MUST 包含何时启用（如编写 Go、提到 omvd、敏感信息）

#### Scenario: Body content unchanged

- **WHEN** 更新某 rules 源 skill 的 `description`
- **THEN** `SKILL.md` 去掉 frontmatter 后的正文 MUST 与更新前一致（仅允许 frontmatter 变化）
