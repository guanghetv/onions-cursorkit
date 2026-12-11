# backend rules 生成遵守评测

主路径：**提示语集 → Cursor Agent 生成代码 → grader 打分**。Agent 复用流程见 `plugins/backend/skills/backend-rule-eval/SKILL.md`。

提示语在 `prompts/`，只描述真实写代码任务，不泄露标准答案。`database-mongo.mdc` 仍是占位，不参与评测。

## 流程

```text
prompts/*.md  ──prepare──►  隔离工作区
                            control/   无 .cursor/rules
                            treatment/ 拷贝对应 .mdc 到 .cursor/rules/
              ──agent──►    Agent 按 PROMPT.md 改工作区
              ──grade──►    写出 `report.md` / `report.json`
```

| 组 | 规则注入 | 含义 |
|---|---|---|
| `control` | 不放 `.cursor/rules` | 模型基线 |
| `treatment` | 安装对应 `.mdc` | 模拟 Cursor 插件 rules |

指标：`lift = treatment_pass - control_pass`。报告里的「规则是否帮助生成」只统计已测 case，并列出 `clauses.json` 中无法用一次生成判定的【强制】条款。`offtopic-no-redis-leak` 检查 Redis/安全规则会不会带偏无关任务。

## 命令

```bash
python3 plugins/backend/evals/run.py self-test
python3 -m unittest discover -s plugins/backend/evals -p "test_*.py" -v

python3 plugins/backend/evals/run.py prepare --out /tmp/backend-rule-eval
python3 plugins/backend/evals/run.py agent --out /tmp/backend-rule-eval
# 或只跑一条：  --case redis-no-keys --arm treatment
# 无 CLI 时：   --dry-run   然后在各目录把 PROMPT.md 交给 Cursor Agent

python3 plugins/backend/evals/run.py grade /tmp/backend-rule-eval
# 报告：/tmp/backend-rule-eval/report.md
# 也可：python3 plugins/backend/evals/run.py report /tmp/backend-rule-eval
```

`agent` 默认用 4 个子 Agent 并发（`--jobs`）。`--resume` 会跳过日志里已有 `[EXIT] 0` 的对照。成功结束后会自动 `grade` 并生成报告。`agent` 会调用本机 `agent -p --yolo --trust --model auto --workspace <沙箱>`；若没有 `agent` 则尝试 `cursor agent`。隔离配置里的模型固定为 Auto，不改用户自己的 `cli-config.json`。

每次生成都单独放到仓库外的临时目录，父目录里的 `AGENTS.md`、`CLAUDE.md`、`.cursor/rules` 不会被扫进去。treatment 只带该 case 要测的 `.mdc`，control 不带规则。进程 `HOME`、`CURSOR_CONFIG_DIR`、`CURSOR_DATA_DIR` 指向一份空配置，只保留登录用的 `cli-config.json`，不加载用户插件、skills、`mcp.json` 和已有会话笔记。登录仍用本机钥匙串，空 HOME 里只链了 `Library/Keychains`。工作区不会改 cursorkit 源码。

没有 Cursor Agent CLI 时，`generate` 仍可用 OpenAI 兼容接口，但那测的是「把规则塞进 system prompt」，不是 Cursor 注入，只作备用。

## 报告

`grade` / `agent` 结束后会写：

- `{工作区}/report.html`：便于阅读的单页报告，可按结论过滤 case
- `{工作区}/report.md`：同样内容的 Markdown
- `{工作区}/report.json`：结构化数据
- `plugins/backend/evals/.runs/latest-report.html` 与 `latest-report.md`：最近一次报告的副本

## 如何读结果

- `lift > 0`：规则有效
- `lift = 0` 且两组都过：模型已会，规则无增量
- `lift = 0` 且两组都不过：规则没被 Agent 遵守，或 case 没打到条款
- `lift < 0`：注入规则后更差

## 增补提示语

1. 在 `prompts/` 新增 `<id>.md`（只写任务，不写标准答案）
2. 在 `cases.json` 增加同 `id` 的 `rule` / `path` / `must` / `must_not` / golden
3. 跑 `self-test`

新增 `.mdc` 后要么加 case，要么写入 `run.py` 的 `SKIP_RULES`。
