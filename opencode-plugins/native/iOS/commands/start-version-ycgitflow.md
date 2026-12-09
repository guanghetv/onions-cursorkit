---
name: /start-version-ycgitflow
id: start-version-ycgitflow
category: iOS Release
description: 开启新版本：改 MARKETING_VERSION（后缀保留）→ commit → push preRelease
---

执行洋葱 iOS 发版 GitFlow：`/start-version-ycgitflow`。

1. 读取并遵循 `~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/SKILL.md` 与 `references/workflows.md` 场景 H。
2. 参数：命令后若有 `x.y.z` 则用该版本；否则 `detect_version.py --ref origin/preRelease --next-minor`。
3. 门禁：工作区干净 → `git fetch` → checkout/pull `preRelease`。
4. **指定版本且已是该版本**：`detect_version.py --ref origin/preRelease`（或工作区）等于目标 `VER` 时，**跳过 bump/commit/push**，只发飞书通知后结束。
5. 否则 `bump_version.py --to <VER>`：只改 `x.y.z`，后缀原样保留（`7.116.0-ED`→`7.117.0-ED`）；`1.0` 不改。
6. commit（`feat: 🎸 修改版本号为…`）并 `git push origin preRelease`。**不创建 MR**。
7. 运行：
   `python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/notify_release.py --event start-version --version "<VER>"`
   - 正常路径：仅 push 成功后通知
   - 已是目标版本：跳过推送后直接通知
8. 消息：`preRelease 已经升级为新版本 <VER>`。通知失败不回滚；明确回复「代码已推送，飞书通知失败」或「版本未变，飞书通知失败」。不要自动重复发送。
9. 简短回复：命令、检测版本、已推送或已跳过、飞书通知结果。
