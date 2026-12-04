# 数字员工规范的管理与构建

日期：2026-11-27  
来源：[数字员工规范](https://guanghe.feishu.cn/wiki/NV4nwQVNeibMXvkGazkcpTRAnac)（revision 731）

## 目标

本仓库管理数字员工的组织级规范，并把它们交给 Cursor、Claude Code、Codex 和通用 agent。

组织级只有四层：通用规范、经验沉淀、技术栈、团队规范。项目根目录的 `AGENTS.md` 和单次需求 spec 留在各业务仓库。运行时把命中的各层取并集，收成一份 SPEC，再按这份 SPEC 开发。

各层写的是不同范围的条款，通常不会就同一件事各写一条。SPEC 保留每一层的正文。只有两层语句互相矛盾时，才按优先级取高层的那一条，低层的其余条款仍然有效。

优先级从高到低：

1. 需求规范
2. 项目规范
3. 团队规范
4. 技术栈规范
5. 经验沉淀
6. 通用规范

## 不在本仓库里的内容

- 各业务仓库的项目规范，以及单次需求 spec。`compose` 在运行时读取它们。
- 飞书、GitLab、Figma、浏览器、日志、链路、数据库等外部能力。它们继续以 MCP 提供，不参与规范优先级。
- `codex-plugins/workspace-specflow`。它保持现有打包方式。

## 源目录

仓库最外层三块并列。人改规范正文、通用技能和 MCP 定义。`specs/` 各级 `AGENTS.md` 与 `mcps/mcp.json` 由构建脚本生成。

```text
specs/
  AGENTS.md
  通用规范/
    AGENTS.md
    安全.md
    MR规范.md
  经验沉淀/
    AGENTS.md
  技术栈/
    后端/
      AGENTS.md
      框架.md
      目录.md
      go-coding-style.md
      go-language-features.md
      go-error-handling.md
      数据库/
        AGENTS.md
        PostgreSQL.md
        MySQL.md
        MongoDB.md
      安全.md
      缓存/
        AGENTS.md
        Redis.md
      ES.md
    前端/
      AGENTS.md
      PC组件/
      APP组件/
      通用规范/
        项目目录规范.md
    测试/
    Native/
      Android/
      iOS/
      鸿蒙/
      通用规范/
    运维/
    大数据/
  团队规范/
    商业化/
    智课/
    硬件/
    技术支撑/
    学习工具/
    电销/
    运维/

skills/
  compose-spec/
    SKILL.md
    scripts/compose.py
  <技能名>/
    SKILL.md

mcps/
  <server名>.json
  mcp.json
```

目录名与飞书文档中的规范树一致。技术栈子目录使用文档中的名称：`后端`、`前端`、`测试`、`Native`、`运维`、`大数据`。团队子目录使用文档中的团队名。

每个规范目录的 `AGENTS.md` 包含本目录说明和子文件索引（`id`、`title`、`description`）。通用 agent 可以沿这棵树阅读 GitLab 上的源。

## 规范文件头

一条规范是一个 Markdown 文件。`kind` 不写在文件头里。规范一律进入 `compose`，不拆成多条 rule。

```yaml
---
id: go-coding-style
title: Go 代码风格
description: Go 代码风格规范（格式化、命名、注释、导入）
globs: ["**/*.go"]
always: false
---
```

| 字段 | 要求 |
| --- | --- |
| `id` | 必填，全树唯一，用作追踪和评测用例的稳定名字 |
| `title` | 必填 |
| `description` | 必填，写入 `AGENTS.md` 索引 |
| `always` | 默认 `false`。为 `true` 时不写 `globs`，选定层后必定进入合并 |
| `globs` | `always: false` 时必填。传了 `--files` 时，至少一个文件命中才进入合并 |

层级由路径决定，不在文件头重复：

| 路径 | 层级 |
| --- | --- |
| `specs/通用规范/` | 通用规范 |
| `specs/经验沉淀/` | 经验沉淀 |
| `specs/技术栈/<名称>/` | 技术栈 |
| `specs/团队规范/<团队>/` | 团队规范 |

## 通用技能与 MCP

`skills/<技能名>/SKILL.md` 是通用技能的源。文件头可带 `plugin`，指向现有市场里的插件名，例如 `frontend`、`fe-figma-flow`、`fe-onion-stack`、`common`。不写 `plugin` 时进入 `common`。投影到各端时去掉 `plugin` 字段，安装包里的 `SKILL.md` 只保留技能本身的字段。

`compose-spec` 不按这个字段分发，固定进入 `spec-kit`。

`mcps/<server名>.json` 是一个 MCP server 配置，可带 `plugin`。不写时进入 `common`。构建时按插件合并为各端的 `mcp.json`，写入前去掉 `plugin` 字段，并另写一份总表 `mcps/mcp.json`（总表保留 `plugin`，便于核对归属）。现有 `plugins/fe-figma-flow/mcp.json` 中的多个 server 拆成多个文件后再参与构建。

## compose

脚本路径：`skills/compose-spec/scripts/compose.py`。Cursor、Claude Code、Codex、通用 agent 使用同一份脚本。

```bash
python3 skills/compose-spec/scripts/compose.py \
  --stack 后端 \
  --team 技术支撑 \
  --project /path/to/repo \
  --requirement /path/to/需求spec.md \
  --files internal/order/refund.go \
  --out .spec/SPEC.md
```

| 参数 | 要求 |
| --- | --- |
| `--stack` | 必填。对应 `specs/技术栈/<stack>/` |
| `--team` | 可选。对应 `specs/团队规范/<team>/` |
| `--project` | 可选。读取该目录根上的 `AGENTS.md` 作为项目规范 |
| `--requirement` | 可选。该文件整体作为需求规范 |
| `--files` | 可选，可重复。放进 Jev 的判断材料，不是硬过滤 |
| `--task` | 可选。本次任务说明。缺省时从 `--requirement` 的正文取材料 |
| `--out` | 默认 `<project>/.spec/SPEC.md`。没有 `--project` 时必须显式传入 |

`compose` 先确定候选范围，再用 Jev 决定哪些规范进入并集，最后把入选文件原样拼成一份 SPEC。它不按标题对齐，也不因为高层出现了某个标题就删掉低层的对应段落。

Jev 是一个快速决策模型。这里只用它做是非判断：给定任务和文件路径，问「这份规范适用于这次任务吗」。一次调用里每个候选一题，只把 `id`、`title`、`description` 和 `globs` 放进题目。规范正文不交给 Jev。返回的是「适用」的概率。概率达到门槛的全部入选，所以结果是并集，不是只留一条。

候选范围先按目录收窄，避免把其他技术栈和其他团队的规范送去判断：

1. `specs/通用规范/`
2. `specs/经验沉淀/`
3. `specs/技术栈/<stack>/` 及其子目录
4. `specs/团队规范/<team>/` 及其子目录

不经过 Jev、直接进入 SPEC 的文件：

- 候选里 `always: true` 的规范。
- `<project>/AGENTS.md`。项目根没有该文件时跳过，并在 trace 中记录缺席。
- `--requirement` 指向的文件。未传 `--team` 或 `--requirement` 时跳过对应层。

其余候选交给 Jev。`--task` 和 `--files` 作为共享材料。默认门槛是 `0.6`，可用环境变量 `SPEC_JEV_THRESHOLD` 覆盖。模型标识固定在 `compose` 的配置里，不写进仓库密钥。调用凭证只从环境读取。

Jev 没有凭证、超时或返回无法解析时，本次改为纳入全部候选。trace 记下回退原因。这样决策服务不可用时，规范不会被静默丢掉。

`.spec/SPEC.md` 的结构：

1. 文首写明：以下各层条款都生效；语句互相矛盾时，以更高层为准。并列出从高到低的六层名称。
2. 然后按从高到低的顺序逐层写入。每一层一个标题，其下每个源文件再一个标题，正文保持源文件原样。
3. 没有选中文件的层不写。

技术栈写可用性 99.99%、团队规范另写 99.999% 时，两段都留在 SPEC 里。模型遇到这一个矛盾时采用团队规范，技术栈里的其他条款继续生效。

输出：

- `.spec/SPEC.md`：各层并集，供本次开发遵守。
- `.spec/trace.json`：每个选中文件的路径、层级和进入原因（`always`、项目或需求文件、Jev 概率、或整层回退）。未入选的候选记概率，不记正文。

这两份文件写在业务项目里，不提交。测试使用临时目录中的夹具，不把 `.spec/` 写入本仓库。

退出码：

| 情况 | 退出码 |
| --- | --- |
| 成功 | 0 |
| 缺少 `--stack`、未知技术栈、未知团队、需求文件路径不存在、无法写输出 | 2 |

成功时向 stdout 打印 `--out` 的路径。失败时向 stderr 打印缺少或无法识别的参数。

## 交给 agent 的两件东西

`skills/compose-spec/SKILL.md` 规定调用时机：

- 修改代码前确认技术栈和团队。
- 能从项目确定的，直接作为 `--stack` 和 `--team`。不能确定时先问人。
- 执行 `compose.py`，然后只按 `.spec/SPEC.md` 实现。
- 规范原文、其他层的 Markdown 不另作约束。

一条始终生效的短 rule 放在 `spec-kit` 中，正文只有这一句：

> 修改代码前先使用 `compose-spec`，之后只遵守 `.spec/SPEC.md`。

这条 rule 不包含规范正文。

各端形态：

| 端 | 短 rule | 技能 | 规范树 |
| --- | --- | --- | --- |
| Cursor | `plugins/spec-kit/rules/compose-first.mdc`，`alwaysApply: true` | `plugins/spec-kit/skills/compose-spec/` | `plugins/spec-kit/specs/` |
| Claude Code | `claude-plugins/spec-kit/rules/compose-first.md`，不写 `paths` | `claude-plugins/spec-kit/skills/compose-spec/` | `claude-plugins/spec-kit/specs/` |
| Codex | `codex-plugins/spec-kit/AGENTS.md` 中的同一句 | `codex-plugins/spec-kit/skills/compose-spec/` | `codex-plugins/spec-kit/specs/` |
| 通用 agent | 仓库根 `AGENTS.md` 中的同一句 | `skills/compose-spec/` | `specs/` |

未选中的技术栈和团队只作为 `spec-kit` 里的文件存在，不进入上下文。

## 其他技能和 MCP 的投影

带 `plugin` 的技能和 MCP 写入对应插件，三个端都写：

- Cursor：`plugins/<plugin>/skills/` 与 `plugins/<plugin>/mcp.json`
- Claude Code：`claude-plugins/<plugin>/skills/` 与 `claude-plugins/<plugin>/.mcp.json`
- Codex：`codex-plugins/<plugin>/skills/` 与 `.codex-plugin/plugin.json` 的 `mcpServers`

构建不覆盖这些插件的 `assets/`、`commands/` 和已有清单文件。清单不存在时，为该插件生成最小清单。

`plugins/common` 的 `/cr` 命令保持手写。`aicr-local`、`create-feature-branch` 作为技能留在 `skills/`，`plugin` 为 `common`。

## 构建与校验

脚本：`scripts/build-agents.mjs`。

步骤：

1. 校验源目录。失败则停止，不写生成物。
2. 刷新 `specs/` 各级 `AGENTS.md`。
3. 合并写出 `mcps/mcp.json`。
4. 生成三个 `spec-kit` 插件。
5. 按 `plugin` 投影其他技能和 MCP。

`node scripts/build-agents.mjs --check` 在生成物与源不一致时以非 0 退出。CI 先跑 `--check`，再跑 `scripts/validate-template.mjs`。

校验失败的条件：

- 规范缺少 `id`、`title` 或 `description`
- `id` 重复
- `always: true` 仍写了 `globs`，或 `always: false` 缺少 `globs`
- 技能目录缺少 `SKILL.md`，或缺少 `name` 与 `description`
- MCP 文件不是单个 server 的 JSON 对象
- `plugin` 不是小写字母、数字和连字符组成的插件名

`compose.py` 的测试放在 `skills/compose-spec/scripts/test_compose.py`，至少覆盖：

- 命中的通用规范、技术栈规范和团队规范三段都出现在 SPEC 中，源正文不被删改
- 同一主题在两层都写了时，两段都保留，文首仍写明矛盾时以更高层为准
- Jev 对多个候选都给出达到门槛的概率时，这些文件全部入选
- `always: true`、项目 `AGENTS.md` 和需求 spec 不发给 Jev
- Jev 不可用时纳入全部候选，并在 trace 记录回退
- 缺少 `--stack`、未知团队、需求路径不存在时退出码为 2
- 项目根没有 `AGENTS.md` 时仍成功，且 trace 记录项目层缺席

测试使用临时夹具，不依赖完整的 `specs/` 树。

## 迁移

分三步。每一步完成后，现有市场插件仍可安装。

### 1. 骨架

增加 `specs/` 目录、`compose-spec` 和 `compose` 测试。第一次构建生成各级 `AGENTS.md` 和三端 `spec-kit`。`plugins/backend/rules` 与 ai-guardrails 同步在这一步保持原样。

### 2. backend

把 `plugins/backend/rules/*.mdc` 的正文移入 `specs/技术栈/后端/`，对应关系：

| 现有 rule | 规范路径 |
| --- | --- |
| `go-coding-style.mdc` | `go-coding-style.md` |
| `go-language-features.mdc` | `go-language-features.md` |
| `go-error-handling.mdc` | `go-error-handling.md` |
| `go-http-api.mdc` | `框架.md` |
| `engineering-conventions.mdc` | `目录.md` |
| `database-pg.mdc` | `数据库/PostgreSQL.md` |
| `database-mongo.mdc` | `数据库/MongoDB.md` |
| `database-redis.mdc` | `缓存/Redis.md` |
| `security-compliance.mdc` | `安全.md` |

Go 的三份规范保持独立文件，`id` 与现有评测用例一致。这些文件不再投影成 `.mdc`。`plugins/backend` 保留评测、`plugin.json` 和 `assets/`。评测 treatment 改为读取对应规范的正文，不再把 `.mdc` 写入隔离工作区。

### 3. frontend 与 common

`scripts/sync-guardrails.mjs` 改为：

- ai-guardrails 的 rules 写入 `specs/技术栈/前端/`
- skills 写入 `skills/<名>/`，并带上今天 `PLUGIN_MAPPING` 中的 `plugin`
- `mcp.json` 拆成 `mcps/<server名>.json`，`plugin` 为 `fe-figma-flow`

同步之后运行 `build-agents.mjs`，再生成 `plugins/frontend`、`plugins/fe-figma-flow`、`plugins/fe-onion-stack` 的技能和 MCP。`.sync-meta.json` 改放在 `specs/技术栈/前端/`。

`plugins/common/rules/doc-writing-zh.mdc` 与 `baseline-branch-hygiene.mdc` 移入 `specs/通用规范/`。

这一步之后，前后端规范通过 `compose` 生效，不再按文件后缀自动注入。

## 安装结果

开发者安装 `spec-kit` 后得到规范树、`compose-spec` 和那条短 rule。需要 Figma、onion 或通用技能时，仍安装对应的现有插件。业务仓库不需要拷贝组织级规范。
