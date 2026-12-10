# Design: 插件 skill 化与通用安装

权威稿：`docs/plans/2026-12-10-skill-first-install-design.md`。

## Boundaries

- 手改 `plugins/<name>/skills/**` 与 `commands/`。
- `plugins/**/rules/*.mdc` 与根目录 `skills.sh.json` 由 `sync` 生成并提交。
- Cursor `pluginRoot` 仍是 `plugins/`。
- 不做检索式 CLI，不自写拷贝安装器，不把 commands 改成各端 skill 入口。

## Data flow

1. 人改 `SKILL.md`。带 `alwaysApply`、`globs` 或 `ruleBody` 的 skill 会生成 rule。
2. `sync` 写出 `plugins/<plugin>/rules/<name>.mdc`，并重写 `skills.sh.json`。
3. `ruleBody: references/always.md` 时，`.mdc` 只内嵌该文件。否则内嵌整个 skill 正文。
4. 各端 hooks 继续从生成的 `.mdc` 投影。
5. Agent Plugins 复制 skills，并把 commands 折成 skills。不再把 rules 折成 skills。
6. `check` 比对生成物与 skill。漂移只报错，不自动改文件。

## Install

- marketplace：rules、hooks、commands、MCP 保持。
- `npx skills add https://gitlab.yc345.tv/backend/cursorkit.git --skill <name>`：只有按需 skill。

## Collision

`be-specflow` 与 `fe-specflow` 的 `dev-workflow` 并入现有 skill，门禁放在 `references/always.md`。

## Test

`python3 -m unittest packaging.tests.test_packaging -v`，外加 `packaging check --all`。
