# Tasks

- [x] 1. 写入/确认 OpenSpec proposal、spec、design、tasks
- [x] 2. 新增 `packaging/skill_rules.py` 与 `project.sync/check` 挂钩（TDD）
- [x] 3. Agent Plugins 停止 `_project_rules_as_skills`
- [x] 4. 扩展 `packaging/tests/test_packaging.py` 覆盖设计测试点
- [x] 5. 迁移 `common` 两条 rules → skills，验证 sync/check
- [x] 6. 迁移其余 rules；`dev-workflow` 使用 `ruleBody`
- [x] 7. 更新 `AGENTS.md`、`README.md`、`docs/multi-agent-plugins.md`
- [x] 8. `python3 -m unittest packaging.tests.test_packaging -v`
- [x] 9. `python3 packaging/cli.py sync --all && python3 packaging/cli.py check --all`

## 验证记录

- 2026-12-10：`python3 -m unittest packaging.tests.test_packaging -v`，24 tests OK。
- 2026-12-10：`sync --all` 与 `check --all` 均为 ok。
- 抽样：`plugins/common/rules/doc-writing-zh.mdc` 含生成标记与 `alwaysApply`；`plugins/be-specflow/rules/dev-workflow.mdc` 只有门禁；`skills.sh.json` 含 13 个 paths；`agent-plugins/backend` 无 `rule-security-compliance`，有源 skill `security-compliance`。
