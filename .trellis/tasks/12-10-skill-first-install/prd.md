# 插件 skill 化与通用安装

## Goal

业务正文以 skill 为中心。现有 `rules/` 转成 `SKILL.md`，由 `packaging` 生成 Cursor rule 与各端 hooks。仓库用根目录 `skills.sh.json` 接入 `npx skills add`。插件市场继续分发完整插件。

## Background

- 唯一手改正文在 `plugins/<name>/`。Claude / Pi / OpenCode / Gemini / Agent Plugins 由 `packaging/` 投影，生成目录禁止手改。
- Cursor 市场的 `pluginRoot` 是 `plugins/`，直接加载其中的 `rules/*.mdc` 与 `skills/`。
- 有 rules 的 9 处：`backend` 8、`frontend` 10、`common` 2、`native/Android` 2、`native/iOS` 2、`workspace-specflow` 2，`be-specflow`、`fe-specflow`、`onion-sdd` 各 1。
- `be-specflow` 与 `fe-specflow` 的 `dev-workflow` 已有同名 skill。rule 是写入门禁，skill 是完整工作流。
- skills CLI 只发现容器目录下最多 3 层的 `SKILL.md`。本仓 skill 在 `plugins/<name>/skills/<skill>/`，native 还多一层平台目录。

## 已确认决策

| 决策 | 结论 | 理由 |
| --- | --- | --- |
| 落地范围 | 源端 skill 化 + 通用 skill 安装。不做 `search` / `retrieve` 语料 | 对齐 modern-web-guidance 的组织与安装面，保留多端投影 |
| 常驻注入来源 | `SKILL.md` frontmatter 是唯一手改源。`packaging` 生成 `plugins/<name>/rules/*.mdc` 与各端 hooks | 正文只维护 skill，同时保留 `alwaysApply` 与 `globs` |
| 通用安装面 | 根目录 `skills.sh.json` 指向各插件 `skills/`，用 `npx skills add` 安装。不自写拷贝安装器 | 市场继续分发 hooks、MCP、commands |
| 两条安装路径 | `npx skills add` 只得到按需 skill。`alwaysApply`、`globs`、hooks 只在 marketplace 安装后生效。文档写明差异 | skills CLI 不能携带 Cursor rule 或 hooks |
| commands | 不把 `commands/` 转成各端 command 的替代。Agent Plugins 仍把 commands 折成 skills | 需求只要求 rules 转 SKILL；Agent Plugins 1.0 没有 commands |
| 迁移范围 | 上述 9 处一次迁完。实现先打通 `common`，再铺开 | 避免长期两套正文 |
| 正文与生成物 | 生成的 `.mdc` 提交进 `plugins/`，文件头标明来源并禁止手改。`check` 比对 skill。同名 skill 已存在时并进该 skill，不新建 `rule-*` | Cursor 从 `plugins/` 读取 rules |
| 安装与校验 | skill 正文不提示「marketplace 已安装就不要再读」；模型自行合并 rule 与 skill。`dev-workflow` 的门禁放在 `references/always.md`，用 `ruleBody` 指向它，生成的 `.mdc` 只含这份门禁。`check` 覆盖正文一致、`skills.sh.json` 覆盖、Agent Plugins 不再把 rule 折成 skill。`AGENTS.md` 把 `plugins/**/rules/*.mdc` 标为生成物 | 无法判断安装来源；整份工作流不能在 glob 命中时注入 |
| 迁移与测试 | 一次性从现有 `.mdc` 生成 skill，之后只保留 skill → rule。不提供反向命令。失败只让 `check` 报错，不自动改文件。测试加在 `packaging/tests/test_packaging.py` | 见设计文档 |

## Requirements

1. 每个现有 rule 都有对应 skill。除 `dev-workflow` 外，skill 目录名等于 rule 文件名。
2. `dev-workflow` 把 `globs` 写进现有 skill，门禁正文只放在该 skill 的 `references/always.md`。
3. `sync` 为带 `alwaysApply`、`globs` 或 `ruleBody` 的 skill 生成 `.mdc`。未带这些字段的 skill 不生成 rule。
4. `check` 在正文漂移、缺 `name` 或 `description`、`globs` 类型不对、`ruleBody` 缺文件、`skills.sh.json` 未覆盖、Agent Plugins 出现 rule 折出来的第二份 skill 时失败。
5. 根目录 `skills.sh.json` 的 `paths` 覆盖仓库里每一个插件 `skills/` 目录，包括 `plugins/native/Android/skills`、`plugins/native/iOS/skills`、`plugins/native/Harmony/skills`。
6. `AGENTS.md`、`README.md`、`docs/multi-agent-plugins.md` 写明两条安装路径，以及 `plugins/**/rules/*.mdc` 禁止手改。

## Acceptance Criteria

- [x] `common` 的两条 rule 由 skill 生成，`alwaysApply` 与 `globs` 与现文一致。
- [x] 其余 7 处 rule 同样由 skill 生成；`dev-workflow` 的 `.mdc` 只有门禁正文。
- [x] 手改生成的 `.mdc` 后，`python3 packaging/cli.py check` 失败（单测覆盖）。
- [x] `python3 -m unittest packaging.tests.test_packaging -v` 通过，并覆盖设计文档里的测试点。
- [x] `skills.sh.json` 列出全部插件 `skills/` paths（供 `npx skills add` 发现）。
- [x] Agent Plugins 投影中不存在 `rule-security-compliance` 这类由 rule 再折出的 skill。

## Out of Scope

- `search` / `retrieve` / `legacy-scan` 式 CLI 语料。
- 把 `commands/` 改成各端的 skill 入口（Agent Plugins 的既有折入除外）。
- 自写把文件拷进目标项目的安装器。
- 取消 `alwaysApply` 或 hooks。
