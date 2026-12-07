# align-claude-rules-layout

## 背景

- Claude 投影把 Cursor `rules/*.mdc` 收成 `skills/<规则名>/SKILL.md`，和 `plugins/<name>/skills/` 混在一起。
- Claude Code 的项目规则格式是 `.claude/rules/*.md`，frontmatter 只读 `paths`。
- 用户已确认：规则放在插件内 `.claude/rules`，不另做安装拷贝；插件启用后这些规则不会自动进会话。

## 目标

- `claude-plugins/<name>/skills/` 只镜像 `plugins/<name>/skills/`。
- `claude-plugins/<name>/commands/` 只镜像 `plugins/<name>/commands/`。
- `plugins/<name>/rules/<stem>.mdc` 投影为 `claude-plugins/<name>/.claude/rules/<stem>.md`。
- `alwaysApply: true` 的规则不写 frontmatter；其余把 `globs` 写成 `paths` 列表。正文保持 `.mdc` 正文。

## 变更

- Claude adapter 停止把 rules 投影成 skills。
- check 要求每条源 rule 有对应 `.claude/rules/<stem>.md`，且 `skills/` 目录名只来自源 skills。
- `plugin.json` 仍不声明 `rules`、`skills`、`commands`。
- 文档中的 Claude 行改为 `.claude/rules/*.md`。
- 去掉 5 个把规则当 Skill 调用的 `skill-fired` grader，保留 `answer.md`。

## 影响范围

- 页面/模块: `packaging/adapters/claude.py`、`packaging/core.py`、`packaging/tests`、`docs/multi-agent-plugins.md`、`AGENTS.md`、`claude-plugins/` 生成物
- 数据/API: 无
- 兼容性: 依赖「规则名 skill」的 Claude 会话不再能通过 Skill 调用这些规则。Pi、Gemini、OpenCode、Agent Plugins 仍把 rules 投影成 skills。

## 不做范围

- 不把 `.claude/rules` 安装或合并进使用方仓库。
- 不改 Pi、Gemini、OpenCode、Agent Plugins 的 rules→skills 投影。
- 不改 Cursor 源目录 `plugins/<name>/` 的布局。
- 不归档 `add-multi-agent-plugin-distribution` 与 `tidy-plugin-package-layout`。二者仍写着 Claude rules→skills；本 change 落地后以本 spec 为准。

## 已确认决策

| 决策点 | 结论 | 来源 |
|--------|------|------|
| rules 落点 | `claude-plugins/<name>/.claude/rules/*.md`，接受插件启用后不自动生效 | 用户确认 |
| alwaysApply | 为 true 时不写 frontmatter，即使同时有 globs | 方案确认 |
| 其余 rules | `globs` 转为 `paths` 列表，正文不另加 description 标题 | 方案确认 |
| 分支 | 在现有 `feature/agents-market` 上实现。该分支不是 `master` / `main` / `develop` / `release/*`，也没有绑定其他 change | 分支门禁未命中 |

## 验证计划

- `python3 -m unittest packaging.tests.test_packaging -v`
- `python3 packaging/cli.py sync --agent claude --all`
- `python3 packaging/cli.py check --agent claude --all`
- 抽样：`go-coding-style.md` 含 `paths`；`commit-rule.md` 无 frontmatter；`skills/go-coding-style` 不存在

## 风险与回滚

- Claude Code 官方插件不会加载插件内 `.claude/rules`。这是已确认行为，回滚方式是恢复 rules→skills 投影。
- 活跃 change `add-multi-agent-plugin-distribution`、`tidy-plugin-package-layout` 与本变更共享 packaging 文件。本次不改它们的 spec。

## References

- 对话中已确认的 Claude 三路投影方案
- https://code.claude.com/docs/en/memory
