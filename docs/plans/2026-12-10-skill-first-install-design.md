# 插件 skill 化与通用安装

任务记录：`.trellis/tasks/12-10-skill-first-install/prd.md`。

参考 [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance) 的组织方式：手改正文是 skill，并用 `npx skills add` 安装。本仓保留 marketplace。Cursor 仍生成 `rules/*.mdc`。其他端只分发 skills，不再投影 hooks。不做检索式语料。

## 边界

- 手改：`plugins/<name>/skills/**`、`commands/`、`mcp.json`。
- 生成后提交、禁止手改：`plugins/**/rules/*.mdc`、仓库根 `skills.sh.json`，以及既有的 `claude-plugins/`、`pi-plugins/`、`opencode-plugins/`、`gemini-plugins/`、`agent-plugins/`。
- 不改：Cursor `pluginRoot`。它仍然是 `plugins/`。
- 不做：`search` / `retrieve`、自写拷贝安装器、把 `commands/` 换成 skill。

## 正文

会生成 rule 的 skill 使用这些 frontmatter 字段：

```yaml
---
name: doc-writing-zh
description: 文档正文使用中文，专有名词与代码保留英文
alwaysApply: true
globs: "**/*.md"
---
```

`globs` 可以是字符串或字符串列表。`name` 与 `description` 必填。

可选字段 `ruleBody` 指向 skill 目录内的一个 markdown 文件，例如 `references/always.md`。写了它时，生成的 `.mdc` 正文只用该文件。没写时，`.mdc` 正文等于 `SKILL.md` 去掉 frontmatter 后的正文。

skill 正文不写「marketplace 已安装就不要再读」这类提示。模型自行合并已注入的 rule 与 skill。

`be-specflow` 与 `fe-specflow` 的 `dev-workflow` 不新建 skill。现有 skill 写入原来的 `globs` 和 `ruleBody: references/always.md`。门禁从现有 rule 移入该文件。

其余 rule 各建一个同名 skill。`name` 等于原文件名。

## 数据流

1. 人改 `SKILL.md` 或它的 `ruleBody` 文件。
2. `python3 packaging/cli.py sync` 扫描带 `alwaysApply`、`globs` 或 `ruleBody` 的 skill，写下 `plugins/<plugin>/rules/<name>.mdc`。
3. `.mdc` 第一行是 `<!-- 由 skills/<name>/SKILL.md 生成，禁止手改。 -->`。使用 `ruleBody` 时，注释同时写上该相对路径。
4. frontmatter 保留 `description`、`alwaysApply`、`globs`。没有的字段不写出。
5. Claude / Gemini / OpenCode / Pi / Agent Plugins 只复制源 skills，不从 `.mdc` 投影 hooks。
6. Agent Plugins 只复制 `skills/`，并把 `commands/` 折成 skills。它不再把 `rules/` 折成 skills。
7. `sync` 重写根目录 `skills.sh.json`。`paths` 是每个实际存在的插件 `skills/` 目录，形式为 `./plugins/<name>/skills` 或 `./plugins/native/<平台>/skills`。

没有 `alwaysApply`、`globs`、`ruleBody` 的 skill 只作为按需 skill，不生成 `.mdc`。

## 两条安装路径

| 路径 | 命令 | 得到什么 |
| --- | --- | --- |
| 完整插件 | 现有 Cursor / Claude / Pi / OpenCode / Gemini marketplace | skills、Cursor 生成的 rules、commands、MCP |
| 通用 skill | `npx skills add https://gitlab.yc345.tv/backend/cursorkit.git --skill <name>` | 按需 skill。没有 Cursor `alwaysApply` |

## 校验

`python3 packaging/cli.py check` 发现下列情况就失败，不改文件：

- skill 缺少 `name` 或 `description`
- `globs` 不是字符串，也不是字符串列表
- `ruleBody` 指向的文件不存在
- 已提交的 `.mdc` 与 skill 当前内容不一致
- 带 `alwaysApply`、`globs` 或 `ruleBody` 的 skill 没有对应 `.mdc`
- 存在 `.mdc` 但没有对应的生成来源
- `skills.sh.json` 的 path 不存在，或某个 `SKILL.md` 不在任一 path 之下
- Agent Plugins 目标里出现由 rule 再折出来的 skill，例如 `rule-security-compliance`

## 迁移

迁移只做一次，不增加长期的反向命令。

1. 先把 `plugins/common/rules/` 的两条转成 skill，跑通 `sync` 与 `check`。
2. 再迁 `backend`、`frontend`、`native/Android`、`native/iOS`、`workspace-specflow`、`onion-sdd`。
3. `be-specflow` 与 `fe-specflow` 按上一节并入现有 `dev-workflow`。
4. 全量 `sync --all` 与 `check --all`。

## 测试

扩展 `packaging/tests/test_packaging.py`，用下面的命令运行：

```bash
python3 -m unittest packaging.tests.test_packaging -v
```

覆盖：

- `common` 生成的 `.mdc` 保留 `alwaysApply` 与 `globs`
- 手改 `.mdc` 后 `check` 失败
- `dev-workflow` 的 rule 正文只有 `references/always.md`
- `skills.sh.json` 覆盖全部插件 `skills/`
- Agent Plugins 不产生 `rule-security-compliance`

## 文档

更新 `AGENTS.md`、`README.md`、`docs/multi-agent-plugins.md`。说明 `plugins/**/rules/*.mdc` 与 `skills.sh.json` 是生成物，以及两条安装路径的差异。正文使用中文。
