---
name: api-automation
description: 用 atc 生成、执行和交付契约优先的接口用例。命令不存在、需要安装 @guanghe-pub/api-testcase-toolkit-new-cli、从需求与 api-spec 生成用例，或执行已冻结制品时使用。
---

# api

接口用例命令行。命令名是 `atc`，包名是 `@guanghe-pub/api-testcase-toolkit-new-cli`。生成和执行分开。用例正文由 CLI 生成，不在对话里手写用例。

查数造数在 `atc run` 内部走 `onion-cli` 和 `cb-cli`。单独的数据查询仍可用 `testdata-cli`。

## 何时使用

要从需求文档和 api-spec 生成接口用例、执行已冻结制品、做只读归因，或把结果交到飞书看板时进入本技能。先完成本文件的安装。

## 安装

需要 Node.js 18 或以上。先检测命令：

```bash
command -v atc && atc --help
```

没有 `atc` 时停在安装，先执行：

```bash
npm i -g @guanghe-pub/api-testcase-toolkit-new-cli --registry https://npm.yc345.tv/
```

内网包带团队默认模型配置。个人覆盖写 `~/.atc/.env` 或当前目录 `.env`，这两个文件不进 Git。配置优先级是当前目录 `.env`，然后 `~/.atc/.env`，然后包内 `config/default.env`。产物默认写在当前目录的 `output/`，可用 `ATC_WORKSPACE` 改位置。

## 使用规范

- 主路径只用 `generate`、`run`、`diagnose`、`deliver`。先生成，再执行。
- `generate` 默认不调模型。只有需要补未映射部分时才加 `--assist`。
- 输入给两份文档：一份需求、一份 api-spec。可以用 `--inputs` 目录、两个 `--doc-url`，或 `--requirements` 加 `--api-spec`。文档角色按正文判断。
- `run` 一般只传 `--artifact`。它先按数据计划准备，再造数和执行。候选 `executionEligible=false` 时，默认在造数前停止；只有明确要求诊断执行才加 `--execution-approved`。
- 执行 FAIL 保持 FAIL。契约要求失败而服务返回成功时，保留缺陷候选，不为了通过率改断言。
- 有飞书看板地址才 `deliver`。没有看板地址时不交付。
- `diagnose` 只读，不改用例。

## 命令入口

参数以当前 `atc <command> --help` 为准。

| 要做的事 | 入口 |
| --- | --- |
| 从需求与 api-spec 生成冻结候选 | `atc generate` |
| 把 Git 上的输入文档下载到本轮目录 | `atc materialize-inputs` |
| 执行已冻结制品 | `atc run` |
| 只做只读归因 | `atc diagnose` |
| 交到飞书看板 | `atc deliver` |

生成产物目录是 `output/<需求名称>-YYYYMMDD-vN/`。

## 结果

以制品里的执行报告为准。报告分别看原始通过率、用例有效率、环境或前置阻塞率，以及被测系统通过率。数据准备失败时标明未执行，不把未执行算成通过。
