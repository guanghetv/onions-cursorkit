## Context

设计权威稿：`docs/plans/2026-12-10-skill-first-install-design.md`。

## Goals / Non-Goals

- Goals：skill 优先、生成 Cursor rules、`skills.sh.json`、迁移 9 处 rules、Agent Plugins 停折 rules。
- Non-Goals：检索 CLI、自写拷贝安装器、改 commands 各端形态。

## Decisions

- `packaging/skill_rules.py` 负责扫描 skill、渲染 `.mdc`、写 `skills.sh.json`、校验。
- `project.sync` 在各端 adapter 之前先跑 skill→rule 与 `skills.sh.json`。
- 生成标记：`<!-- 由 skills/<name>/SKILL.md 生成，禁止手改。 -->`；有 `ruleBody` 时注释附路径。
- marketplace 跳过句写在会生成 rule 的 skill 正文首句。

## Risks / Trade-offs

- Cursor 同时加载 rule 与同名 skill → 用跳过句降低双份上下文。
- `npx skills add` 无 alwaysApply → 文档标明两条路径。
