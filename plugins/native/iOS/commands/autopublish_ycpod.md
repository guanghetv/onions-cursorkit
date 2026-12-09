---
name: /autopublish_ycpod
id: ios-pod-autopublish-ycpod
category: iOS Pod Release
description: 扫描 Podfile :path 本地库，一键提交/合入/升版本发版，并改回版本号依赖
---

执行洋葱 iOS 子库一键发版：`/autopublish_ycpod`。

1. 读取并遵循 `~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/SKILL.md` 与 `references/workflows.md` 的 **Autopublish** 章节。
2. 在主工程根目录执行（默认 dry-run）：
   ```bash
   python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-pod-slave-release/scripts/autopublish.py
   ```
   可选：`--name <Pod>`、`--line middleschool|platform|teacher`、`--bump patch|minor`（仅中台）、`--json`。
3. 流程：扫 Podfile `:path` → 本地有改动则 commit → 非 `main`/`master` 则合入默认分支 → 算版本（业务库=`主工程版本.N`；中台按复杂度 patch/minor）→ publish（tag + specs）→ 主工程 Podfile 改回 `'x.y.z'`（**不** commit 主仓）。
4. 先展示 dry-run 计划；用户确认后再加 `--execute` 执行。
5. 简短回复：库列表、拟版本 / bump 理由、dry-run 或已执行结果、Podfile 是否已改写。
