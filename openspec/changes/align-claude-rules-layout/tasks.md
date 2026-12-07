# Tasks

- [x] 确认 Tier 1 范围与升级红线
- [x] 写入 proposal/spec/tasks
- [x] 为 Claude rules 转换与目录分轨补失败测试
- [x] 实现 Claude adapter，并让 check 覆盖分轨
- [x] 更新 `docs/multi-agent-plugins.md` 与 `AGENTS.md`
- [x] 去掉 5 个规则型 `skill-fired` grader
- [x] 执行 `python3 -m unittest packaging.tests.test_packaging -v`
- [x] 执行 `python3 packaging/cli.py sync --agent claude --all` 与 `check --agent claude --all`
- [x] 抽样核对 `go-coding-style.md` 与 `commit-rule.md`

## 验证记录

- 2026-12-07：`python3 -m unittest packaging.tests.test_packaging -v`，13 tests OK。
- 2026-12-07：`python3 packaging/cli.py sync --agent claude --all` 后 `check --agent claude --all` 为 ok。
- 抽样：`claude-plugins/backend/.claude/rules/go-coding-style.md` 含 `paths: "**/*.go"`；`commit-rule.md` 与 `security-compliance.md`、`baseline-branch-hygiene.md` 无 frontmatter；`engineering-conventions.md` 拆成 4 条 paths；`fe-engineering-monorepo.md` 保留 YAML 列表。`skills/go-coding-style` 不存在，`skills/backend-rule-eval` 仍在。`pi-plugins/backend/skills/go-coding-style/SKILL.md` 仍在。
- `git check-ignore`：`claude-plugins/backend/.claude/rules/go-coding-style.md` 未被忽略；仓库根 `.claude/` 仍被 `/.claude/` 忽略。
