---
name: commit-rule
description: "Commit 信息规范：约定式提交格式、类型与中文描述要求。. Apply whenever relevant in this session."
---

# Commit 信息规范

- 生成 commit 信息时，必须使用简体中文
- 请根据Commit (Diff of Working State)修改的类型进行相似分类，然后生成多条提交日志的命令行，不需要解释，直接给出所有命令行，比如:

  - git add xxx
  - git commit -m "xxx"
  - git add yyy
  - git commit -m "yyy"

- 遵循 Conventional Commits 格式：`<类型>(<范围>): <描述>`
- 常用类型：
  - feat: 新功能
  - fix: 修复问题
  - refactor: 重构代码
  - style: 样式调整
  - docs: 文档更新
  - chore: 构建/工具相关
- 描述要简洁明了，不超过100个字符
- 如有必要，可添加详细说明（换行后列出要点）
