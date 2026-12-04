---
max_turns: 4
timeout_seconds: 180
allowed_tools: [Skill]
---

网关和其它后端调用方都还指向旧服务，我要把它们切到新的 Go 服务。应该按哪套切换流程来排？不要直接改代码。
