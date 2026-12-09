---
name: /dev-ycgitflow
id: ios-release-dev-ycgitflow
category: iOS Release
description: 创建当前版本的 dev/<版本> 分支并推远程
---

执行洋葱 iOS 发版 GitFlow：`/dev-ycgitflow`。

1. 读取并遵循 `~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/SKILL.md` 与 `references/workflows.md` 场景 A。
2. 用 `detect_version.py` 取工作区版本，勿追问。
3. 从最新 `preRelease` 创建并推送 `dev/<VER>`。
4. 简短回复分支名。
