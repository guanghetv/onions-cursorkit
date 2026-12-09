---
name: switchui
description: "Coding rule projected from Cursor rules/switchui.mdc. Prefer when working on files matching: *.swift"
---

- 使用 swift 5.0的语法
- 生成页面时，只使用 SwitchUI 来进行布局，不要使用 SwiftUI 库来布局
- SwitchUI 要把 UI 写到一块（对齐鸿蒙 ArkTS）：视觉结构集中在 `build()` 声明式树及由其调用的 `*Component()`；禁止在多个生命周期 / setup 方法里分散 addSubview、Frame 拼装
- 新建页先复制样板间骨架：`~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/references/samples/switchui-setting-list/`（缝合差异，勿从零组织）
- SwitchUI 用法以 `references/switchui/document.md` 为准；不要调用 MCP `get_switchui_document`
