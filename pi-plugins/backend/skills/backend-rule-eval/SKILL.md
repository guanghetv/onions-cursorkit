---
name: backend-rule-eval
description: >-
  评测 backend rules 的生成遵守率。用提示语集驱动 Cursor Agent，对照 control（无规则）与 treatment（只注入该 case 的 .mdc），再按 grader 计算 lift，并写出 HTML / Markdown 报告。
  适用于全量评测、重跑超时、核对报告准确性，以及刷新 report.html。评测时不要注入其他 rule，不要启用记忆、Mem0、MCP 或用户 skills。
---

# backend rules 评测

主路径是 `plugins/backend/evals/run.py`：提示语 → 隔离工作区 → Cursor Agent → grader → `report.html`。不要绕过 runner 手写 `agent` 命令，也不要用 `generate`（那是把规则塞进 system prompt，不是 Cursor 注入）。

## 隔离

评测进程必须保持 runner 里的空 `HOME`：

- treatment 只放该 case 的 `.mdc`。`offtopic-no-redis-leak` 只用 `cases.json` 的 `inject_rules`。
- control 不放 `.cursor/rules`。
- 不加载用户插件、skills、`mcp.json`、会话笔记、Mem0。登录只靠本机钥匙串。
- 工作区放在仓库外，父目录的 `AGENTS.md`、`CLAUDE.md`、`.cursor/rules` 不能被扫进去。
- 本对话不要调用记忆或 MCP。不要把其他 rule 写进提示语。

新一轮使用新目录 `plugins/backend/evals/.runs/round-YYYYMMDD-isolated`。不要覆盖已有轮次。

## 全量

在仓库根目录执行。`prepare` 会清空目标目录里的对照，只用于新一轮。

```bash
python3 plugins/backend/evals/run.py self-test
python3 plugins/backend/evals/run.py prepare --out plugins/backend/evals/.runs/round-YYYYMMDD-isolated
python3 plugins/backend/evals/run.py agent --out plugins/backend/evals/.runs/round-YYYYMMDD-isolated --jobs 4 --timeout 600
```

`agent` 结束后会自己 `grade`，写出 `report.html`、`report.md`、`report.json`。单条对照用 `--case <id> --arm control|treatment|both`。日志出现 `Authentication required` 时停掉，提示先在本机执行 `agent login`。

## 重跑

已有轮次不要再 `prepare`。

只重跑「日志有 `[TIMEOUT]` 或 `[EXIT]` 不是 0，且目标文件仍是 `package placeholder` 或 `-- TODO`」的 arm。超时但文件已经写完、grader 已通过的 arm 不要覆盖。

不要用 `--resume` 把所有非 0 退出一把重跑。按 arm 调用：

```bash
python3 plugins/backend/evals/run.py agent \
  --out plugins/backend/evals/.runs/round-YYYYMMDD-isolated \
  --case <id> --arm <control|treatment> --timeout 900
```

全部补跑结束后再 `grade` 一次。

## 报告

给人看时打开 `{轮次}/report.html`。Markdown 与 JSON 一并保留。

```bash
python3 plugins/backend/evals/run.py grade plugins/backend/evals/.runs/round-YYYYMMDD-isolated
# 只按已有 report.json 重画页面，不重跑 Agent：
python3 plugins/backend/evals/run.py report plugins/backend/evals/.runs/round-YYYYMMDD-isolated
```

`grade` / `report` 会写：

- `{轮次}/report.html`：单页报告。顶部可跳到总览、逐条、失败和建议；长列表按规则分组；逐条结果可按结论过滤
- `{轮次}/report.md`、`report.json`
- `plugins/backend/evals/.runs/latest-report.html` 与 `latest-report.md`

HTML 里英文术语旁有感叹号。点击展开中文解释，再点一次或点空白处关闭。术语表在 `run.py` 的 `GLOSSARY`，至少覆盖：

| 术语 | 含义 |
|---|---|
| `treatment` | 实验组，只注入要测的规则 |
| `control` | 对照组，不放规则 |
| `lift` | treatment 通过 − control 通过 |
| `case` | 一条评测题 |
| `offtopic` | 误触发检查，题目与规则无关 |
| `compliance` | 合规对照，题目正对这条规则 |
| `grader` | 正则自动打分器 |
| `must` / `must_not` | 必须命中 / 禁止命中 |
| `untestable` / `partial` | 无法一次生成判定 / 只测了能判定的部分 |
| `cursor-agent` / `backend rules` | 本机 Agent / 被评测的规则集 |

改术语解释或页面样式后，对已有轮次跑 `report`，不要重新 `prepare`。

## 核对报告

`grade` 的通过数必须和目录里的源码一致。读结论前先把无效样本摘出去：

- 占位文件配超时：该 arm 无效。任一 arm 无效，整组不能写成「规则有效 / 未生效 / 负向」。
- 超时但目标文件已是完整实现，且 grader 通过：可以保留该 arm。
- `error-return-interface`：`must_not` 为 `\*MyError\)`。`ReturnErr() error` 才是条款；`func (e *MyError) Error()` 的接收者会误伤。两边都返回 `error` 时记为模型已会。
- `redis-must-ttl`：正则要求 `Set` 同一行出现 `time.`。TTL 在辅助函数里时先读源码，再决定是否真失败。
- 总览的通过数含 `offtopic`。平均 lift 只算 compliance。`offtopic` 只看无关任务有没有被带偏。

向用户报告时分开写：有效对照的 lift，以及被超时或误伤排除的 case。优先给 HTML 路径。

报告末尾的「建议改进」由本轮对照自动生成，不要手写另一套结论：

1. 可以移除：占位规则；全部已测 case 都是「模型已会」的整份规则；以及同一份规则里无增量的单条条款。仍有 lift 的条款留在强制里。
2. 需要完善信息：`untestable` / `partial` 条款（缺版本、阈值或条件），以及注入后两组仍然不过的条款。两组都不过时先排除 grader 误伤，再改规则正文。

## 读结果

- `lift > 0`：规则有效
- `lift = 0` 且两组都过：模型已会
- `lift = 0` 且两组都不过：规则未把生成拉过 grader
- `lift < 0`：注入规则后更差
