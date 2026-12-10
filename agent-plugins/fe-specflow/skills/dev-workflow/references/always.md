# ⛔ 写入门禁（本 Rule 被 glob 触发时强制生效）

**以下两条门禁在你要写入匹配文件时自动激活，不可跳过。**

## 门禁 1：写入 `openspec/changes/**` 前

你正在触碰 OpenSpec 变更目录。写入前**必须**同时满足以下三项，否则**立即停止写入**并告知用户原因：

1. 本对话中已**正式 Read 并遵循** `superpowers:brainstorming` 技能流程（"做了实质性澄清"≠"正式调用"——必须 Read SKILL.md 并按其流程执行）
2. 前端灰区讨论已完成，或已声明跳过并给出跳过理由（见 `dev-workflow` 步骤 1e 跳过条件）
3. 用户已用自然语言**明确放行**进入落盘阶段

## 门禁 2：修改业务代码（`.vue/.ts/.tsx/.jsx/.js/.css/.scss/.less`）前

你正在触碰前端业务代码。修改前**必须**同时满足以下三项，否则**立即停止修改**并告知用户原因：

1. `openspec/changes/<change-id>/tasks.md` 已存在——若不存在，说明 OpenSpec 制品未完成，须先走完 proposal → specs → tasks
2. 用户已在对话中**确认** tasks 内容
3. 当前 task 遵循 TDD——测试代码须先于实现代码写入（纯配置/样式微调除外）
