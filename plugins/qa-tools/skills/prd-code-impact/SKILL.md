---
name: prd-code-impact
description: 用 prd-code-impact 在 PRD 评审阶段解析实现仓库。命令不存在、需要从 Git 安装，或要根据部门、小组和 PRD 文本得到最多 3 个 GitLab 仓库时使用。
---

# prd-code-impact

PRD 评审阶段的只读代码影响解析。命令名是 `prd-code-impact`，仓库是 `git@gitlab.yc345.tv:dehua/prd-code-impact.git`。代码写完之后的 git diff 走 `@guanghe-pub/qa-impact`。

## 何时使用

PRD 还没有对应提交，要确定落到哪些公司 GitLab 实现仓库时进入本技能。先完成本文件的安装。参数以当前 `prd-code-impact --help` 为准。

## 安装

需要 Python 3.9 或以上，没有第三方依赖。安装者需要本仓库的 pull 权限，并已配置 Git SSH。本工具不发布到 npm。

```bash
git clone git@gitlab.yc345.tv:dehua/prd-code-impact.git
cd prd-code-impact
make install
prd-code-impact --version
```

`make install` 等价于 `python3 -m pip install --user .`。不想安装时，在仓库根目录用 `python3 -m prd_code_impact` 代替。更新时在该目录执行 `git pull` 后再 `make install`。

## 使用规范

- `--department` 和 `--group` 必填。`--text-file` 优先于 `--text`。
- 仓库按三档收集，去重后最多 3 个：PRD 里的 `https://gitlab.yc345.tv/<组>/<项目>`、模块负责人表、部门已核实关键词。
- 任何一档为空都停止。不要改走全库 `search_wiki` 猜仓库。
- `product/pm_workflow` 是产品文档仓，跳过并写入 `evidence_gaps`。
- 当前已核实关键词只覆盖 `学习工具`。其他部门先补模块表或核实关键词，不套用学习工具的词。
- 不读 git diff，不 clone 业务仓库，不修改已有项目。
- `code_hit` 只接受证据正文里的仓库内文件路径、HTTP 路由或符号。词形命中、空结果、`Target not found` 记入 `evidence_gaps`。

## 命令入口

| 要做的事 | 入口 |
| --- | --- |
| 确认已安装 | `prd-code-impact --version` |
| 用标题和正文解析仓库 | `prd-code-impact --department <部门> --group <小组> --title "<标题>" --text "<正文或摘要>"` |
| 正文来自文件 | 把 `--text` 换成 `--text-file ./prd.md` |
| 带上模块表、图谱仓库清单和 CodeWiki 证据 | 追加 `--modules-file`、`--graph-repos-file`、`--evidence-file` |

仓库身份用 GitLab 的「组/项目」，与 CodeWiki 图谱规范名一致。完整参数、输入文件格式和命中顺序见该仓库的 `docs/command-reference.md`。

## 结果

stdout 只输出一份 JSON。参数错误写在 stderr，退出码为 2。

| 字段 | 说明 |
| --- | --- |
| `code_targets` | 交给后续影响分析的仓库。`repository` 是图谱规范名，可作为 `analyze_code_impact` 的 `repo` |
| `code_targets_resolved` | 解析出的仓库数，0 到 3 |
| `repositories` | 解析过程，含 `source` 和 `reason` |
| `code_hits` | 形如 `codewiki·<组>/<项目>/<路径>` 的代码落点。没有 `--evidence-file` 时为空 |
| `codewiki_real_hit` | `code_hits` 的数量 |
| `evidence_gaps` | 未能形成命中的原因，原样保留 |

`code_targets` 为空时，结论是当前 PRD 没有解析出实现仓库，并带上 `evidence_gaps`。
