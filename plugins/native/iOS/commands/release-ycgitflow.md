---
name: /release-ycgitflow
id: ios-release-release-ycgitflow
category: iOS Release
description: 发版：合入 Releaseing、飞书通知，并自动开启下一版本
---

执行洋葱 iOS 发版 GitFlow：`/release-ycgitflow`。

1. 读取并遵循 `~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/SKILL.md` 与 `references/workflows.md` 场景 D。
2. 版本用 `detect_version.py --ref origin/preRelease`，勿追问。记下该值作为本轮发版 `VER`。
3. `Releaseing` merge `preRelease` 后 `git push origin Releaseing`。
4. **仅 push 成功后**运行：
   `python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/notify_release.py --version "<VER>"`
5. 消息：`@所有人 <VER>版本代码 已经合入到 Releaseing 分支功能`。
6. 通知失败不回滚合并；明确回复「代码已推送，飞书通知失败」及错误。不要自动重复发送。
7. **push 成功后（无论通知成败）自动执行场景 H `/start-version-ycgitflow`**（无参数，即 `preRelease` next-minor）：改版本 → commit → push `preRelease`。若 start-version 失败，保留已完成的 Releaseing 合入，单独报错。
8. 简短回复：发版版本、已推送、飞书结果、下一版本结果。
