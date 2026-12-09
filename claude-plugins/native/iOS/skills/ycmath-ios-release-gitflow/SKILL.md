---
name: ycmath-ios-release-gitflow
description: >-
  Use when handling YCMath iOS releases or slash commands like
  /start-version-ycgitflow, /dev-ycgitflow, /feat-ycgitflow,
  /release-ycgitflow, /tag-ycgitflow, /hotfix-ycgitflow, or mentions of
  GitFlow, Releaseing, preRelease, onionMaster, MARKETING_VERSION.
---

# YCMath iOS 发版 GitFlow

权威：[iOS GitFlow](https://guanghe.feishu.cn/docs/doccn55KDI7XqTIAal2CXEjVH3c)。细节：[workflows.md](references/workflows.md)。

**原则**：版本从工程识别，用户未指定不追问；改版本只动 `x.y.z`，后缀保留（`7.116.0-ED`→`7.117.0-ED`）。常规发版不建 MR；**HotFix 回灌 `preRelease` 必须提 MR**。

## 命令路由

| 命令 | 场景 | 版本来源 |
|------|------|----------|
| `/start-version-ycgitflow` | H 开启新版本 → bump → commit → push `preRelease` → 飞书升版通知 | `origin/preRelease --next-minor` |
| `/start-version-ycgitflow x.y.z` | 同上；若 `preRelease` 已是该版本则跳过改号/推送，只发飞书 | 用户指定 |
| `/dev-ycgitflow` | A 创建 `dev/<VER>` | 工作区 |
| `/feat-ycgitflow <slug>` | B 创建 `feat/<VER>/<slug>` | 工作区 |
| `/release-ycgitflow` | D `preRelease` → `Releaseing` → 飞书 @所有人 → **自动跑 H 开下一版本** | `origin/preRelease` |
| `/tag-ycgitflow` | E1 常规：`Releaseing`→`onionMaster`+Tag，有未合入改动则 MR 回灌 `preRelease`（无则跳过）；E2 `hotfix/*`：hotfix→`onionMaster`+Tag→MR 回灌 | E1=`Releaseing`；E2=hotfix 分支 |
| `/hotfix-ycgitflow` | F 开 hotfix 分支；上线再跑 `/tag-ycgitflow` | `origin/onionMaster --next-hotfix` |

自然语言（「开启新版本」「发版」等）映射到上表同一场景。

## 门禁

1. 工作区不干净 → 停  
2. `git fetch origin`  
3. 跑 `scripts/detect_version.py`（见上表）并报：`检测版本：…`  
4. 执行 [workflows.md](references/workflows.md) 对应章节；force push / 删远程 / 改已发布 Tag 须确认  

## 脚本

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/detect_version.py [--ref <ref>] [--next-minor|--next-hotfix]
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/bump_version.py --to <x.y.z>
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/notify_release.py --version <x.y.z> [--event release|start-version]
```

## 回复

```text
/<命令>
检测版本：<x.y.z>
已执行：…
```
