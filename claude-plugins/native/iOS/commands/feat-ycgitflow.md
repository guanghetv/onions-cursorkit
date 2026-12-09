---
name: /feat-ycgitflow
id: ios-release-feat-ycgitflow
category: iOS Release
description: 创建 feat/<版本>/<slug> 功能分支并推远程
---

执行洋葱 iOS 发版 GitFlow：`/feat-ycgitflow <slug>`。

1. 读取并遵循 `~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/SKILL.md` 与 `references/workflows.md` 场景 B。
2. `<slug>` 取自命令参数；缺失则只问 slug，不问版本。
3. 版本用 `detect_version.py`；优先从 `dev/<VER>` 拉出，不存在则用 `preRelease`。
4. 创建并推送 `feat/<VER>/<slug>`。
5. 简短回复分支名。
