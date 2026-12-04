---
name: command-pm-proto
description: "生成或迭代需求原型（prototypes/ + 可选 assets 截图），默认快速迭代；首轮锁定视觉基线，迭代后快速验收。"
---

# /pm-proto

在需求目录中快速生成或更新原型资产。该命令只负责原型，不做 PRD 确认。

**门禁（不可跳过）**：须先 **Read 并遵循 `superpowers:brainstorming`**，与产品确认执行模式与本轮变更单后，才可写入 `prototypes/`。禁止「先出一版」代替澄清。

默认按“保留/新增/删除/调整”变更单做局部更新。扫描工作区之前先调用 CodeWiki `search_wiki`。页面只留核心流程和交互，不写占位文案和操作引导。首轮确认后锁定视觉与交互基线，改基线需显式确认。迭代结束后执行 `/pm-spec`。无截图也可继续（不阻断）。
