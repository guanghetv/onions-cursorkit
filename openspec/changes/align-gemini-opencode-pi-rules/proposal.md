# align-gemini-opencode-pi-rules

## 背景

- Pi 与 Gemini 把 Cursor `rules/*.mdc` 收成 skills，和源 skills 混在一起。
- OpenCode 把 rules 收成 `rules/*.md`，但丢掉 `globs`，并把 `description` 再写成标题。
- 三端都没有 Claude 的 `paths` 规则目录。官方规则入口分别是 Gemini `GEMINI.md`、OpenCode `instructions`、Pi `AGENTS.md`。

## 目标

- 三端 `skills/` 只镜像 `plugins/<name>/skills/`。
- commands 保持各端官方形态：Gemini `commands/*.toml`，OpenCode `commands/*.md`，Pi `prompts/*.md`。
- rules 按官方入口投影，不再进入 skills。

## 变更

- 非 `alwaysApply` 的规则正文前加 `<!-- paths: ... -->`，保留 globs。`alwaysApply: true` 不写这条注释，即使同时有 globs。正文不另加 description 标题。
- Gemini：`rules/<stem>.md`，`GEMINI.md` 用 `@./rules/<stem>.md` 引入，`gemini-extension.json` 设置 `contextFileName`。
- OpenCode：`rules/<stem>.md`，`opencode.json` 的 `instructions` 为 `["rules/*.md"]`。
- Pi：用 `extensions/onion-rules.js` 按 Cursor 条件注入。`alwaysApply: true` 进入每次 `before_agent_start`；其余规则在 `read` / `edit` / `write` 命中 `globs` 时注入。不写 `AGENTS.md`。
- Agent Plugins 与 Claude 投影不变。

## 影响范围

- 页面/模块: `packaging/core.py`、`packaging/adapters/{gemini,opencode,pi,base}.py`、`packaging/tests`、`docs/multi-agent-plugins.md`、`AGENTS.md`、三端生成物
- 数据/API: 无
- 兼容性: Pi / Gemini 上不再存在由 rules 变出来的 skill。三端都没有路径作用域，带 globs 的规则在被官方入口加载时也会整份进入上下文，范围只留在注释里。

## 不做范围

- 不改 Claude `.claude/rules` 与 Agent Plugins 的 rules→skills。
- 不把 rules 安装进使用方仓库。
- 不改 Cursor 源目录。
- 不改未归档的 `tidy-plugin-package-layout`。该 change 仍要求 Pi/Gemini 把 rules 投影成 skills；本 change 落地后以本 spec 为准。

## 已确认决策

| 决策点 | 结论 | 来源 |
|--------|------|------|
| 流程 | 与 Claude 投影相同：OpenSpec、测试、adapter、sync/check | 用户要求同样流程 |
| 官方入口 | Gemini `GEMINI.md`，OpenCode `instructions`，Pi `AGENTS.md` | 各端官方文档 |
| globs | 无 `paths` 字段，写入 HTML 注释；`alwaysApply: true` 省略注释 | 沿用 Claude 的 alwaysApply 优先 |
| 分支 | 在 `feature/agents-market` 上实现。该分支不是受保护分支，Trellis 任务的 `branch` 为空，不构成跨 change 绑定 | 分支门禁未命中 |

## 验证计划

- `python3 -m unittest packaging.tests.test_packaging -v`
- `python3 packaging/cli.py sync --agent gemini --all`
- `python3 packaging/cli.py sync --agent opencode --all`
- `python3 packaging/cli.py sync --agent pi --all`
- 对上述三端执行 `check --agent <agent> --all`
- 抽样 backend `go-coding-style` 与 frontend `commit-rule`

## 风险与回滚

- Gemini 扩展启用后会通过 `GEMINI.md` 加载全部规则。回滚是恢复 rules→skills。
- 在 `gemini-plugins/<name>/` 或 `pi-plugins/<name>/` 目录内开工时，官方文件会被该端读到。

## References

- https://geminicli.com/docs/cli/gemini-md/
- https://opencode.ai/docs/instructions
- https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/configuration.md
