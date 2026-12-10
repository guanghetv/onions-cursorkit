# add-skill-first-install

## Why

插件规范正文仍以 Cursor `rules/*.mdc` 为主，跨 Agent 只能靠投影；通用 skill 安装（`npx skills add`）又发现不了 `plugins/<name>/skills/`。需要改成 skill 优先，并保留 marketplace 的常驻注入。

## What Changes

- `SKILL.md` frontmatter（`alwaysApply` / `globs` / `ruleBody`）成为唯一手改源；`packaging sync` 生成并提交 `plugins/**/rules/*.mdc`。
- 根目录 `skills.sh.json` 由 sync 生成，接入 `npx skills add`。
- 现有 9 处 rules 迁成 skill；`dev-workflow` 门禁用 `ruleBody`。
- Agent Plugins **BREAKING**：不再把 `rules/` 折成 skills（源 skills 已覆盖）。
- 更新 `AGENTS.md`、`README.md`、`docs/multi-agent-plugins.md`。

## Capabilities

### New Capabilities

- `skill-first-packaging`：skill → rule 生成、`skills.sh.json`、校验与 Agent Plugins 行为。

### Modified Capabilities

- 无（仓库尚无对应 OpenSpec 基线 capability）。

## Impact

- 代码：`packaging/`、`plugins/**/skills`、`plugins/**/rules`、根 `skills.sh.json`、各端生成目录。
- 安装：marketplace 仍带 hooks；`npx skills add` 只有按需 skill。
- 兼容：Agent Plugins 包不再含由 rules 折出的 skill 名（如原 `go-coding-style` 若仅来自 rule，需改为源 skill）。

## 已确认决策

| 决策点 | 结论 | 来源 |
|--------|------|------|
| 落地范围 | 源端 skill 化 + `skills.sh.json`，不做检索语料 | 用户确认 D |
| 常驻注入 | skill frontmatter → 生成 Cursor rules / hooks | 用户确认 |
| 两条安装路径 | skills CLI 按需；marketplace 常驻 | 用户确认 |
| 迁移范围 | 9 处 rules 一次迁完，先 common | 用户确认 |

## 验收

- packaging 单测覆盖设计中的测试点。
- `sync --all` 与 `check --all` 通过。
- 生成的 `.mdc` 与 skill 一致；手改即 check 失败。
- Agent Plugins 无 `rule-*` 折出 skill。

## References

- `docs/plans/2026-12-10-skill-first-install-design.md`
- `.trellis/tasks/12-10-skill-first-install/prd.md`
