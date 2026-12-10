---
name: doc-writing-zh
description: >-
  文档正文使用中文，专有名词、代码、命令与 URL 保留英文。在编写或修改 Markdown/文档，或用户提到文档规范、中文文档、专有名词翻译时启用。
globs: "**/*.md"
alwaysApply: true
---

# 文档语言规范

- 文档正文使用中文表达。
- 专有名词、代码标识、命令、URL 等必须保留英文原文，不要翻译。
- 代码块、内联代码与配置键名保持原样。

## 示例

```markdown
<!-- ✅ 正确 -->
请在 `README.md` 中说明如何运行 `npm run build`，并附上 GitHub 仓库链接。

<!-- ❌ 错误 -->
请在 `README.md` 中说明如何运行 `npm run build`，并附上 吉特哈布 仓库链接。
```
