---
name: /hotfix-ycgitflow
id: ios-release-hotfix-ycgitflow
category: iOS Release
description: 线上 HotFix：拉分支 → Releaseing → Tag → 回灌 preRelease
---

执行洋葱 iOS 发版 GitFlow：`/hotfix-ycgitflow`。

1. 读取并遵循 `~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/SKILL.md` 与 `references/workflows.md` 场景 F。
2. `BASE`/`HOT` 用 `detect_version.py --ref origin/onionMaster`（HOT 加 `--next-hotfix`），勿追问。
3. 同名远程分支或 Tag 已存在则停止。
4. 拉 `hotfix/<HOT>` 并推远程（本命令默认只开分支）。
5. 修完并 bump 后，在 hotfix 分支再执行 `/tag-ycgitflow`（走 E2：合 `onionMaster` → Tag → MR 回灌 `preRelease`）。
6. bump 时只改 `x.y.z`，后缀保留。
7. 简短回复：BASE、HOT、已执行步骤。
