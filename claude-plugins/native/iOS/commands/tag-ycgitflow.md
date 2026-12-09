---
name: /tag-ycgitflow
id: ios-release-tag-ycgitflow
category: iOS Release
description: 上线打 Tag；有未合入改动则 MR 回灌 preRelease（无改动则跳过）
---

执行洋葱 iOS 发版 GitFlow：`/tag-ycgitflow`。

1. 读取并遵循 `~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/SKILL.md` 与 `references/workflows.md` 场景 E。
2. 看当前分支：
   - **`hotfix/<x.y.z>`** → E2：hotfix → `onionMaster` → Tag → MR 回灌 `preRelease`。
   - **其它** → E1：`Releaseing` → `onionMaster` + Tag；再用
     `git rev-list --count origin/preRelease..origin/onionMaster`
     判断：`>0` 则开 `chore/backport-<VER>` 并向 `preRelease` 提 MR；`=0` **跳过回灌**。
3. 版本：hotfix 用分支名；常规用 `detect_version.py --ref origin/Releaseing`。Tag 不加 `v`。
4. 简短回复：路径、版本、Tag、是否回灌 / MR 链接。
