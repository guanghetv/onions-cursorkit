---
name: onion-appstore-submit
description: >-
  把洋葱学园-AI超级进化提交到 App Store：先在 Jenkins 触发 Releaseing 打包。
  Jenkins 会自己把包传到 App Store Connect，不要再下载或 asc builds upload。
  创建商店版本、挂上这次构建、写入更新说明。出口合规永远选否。
  只有用户明确说「并审核」或「提交审核」时才调用审核提交；否则停在待审核前，交给操作者。
  用户说提审、传包、提交 App Store、上传商店、创建商店版本，或提到
  洋葱学园、com.yangcong345.match、990959871、YCMath_AppStore 时使用。
---

# 洋葱学园 App Store 提审

只处理这一个 App，走社区 CLI `asc`（不是 Apple 官方工具）。广告标识、截图、描述、关键词、审核联系人全部沿用上一版。本次只改版本号、What's New、分阶段发布和出口合规。

分阶段发布固定选第二项「使用分阶段发布，在 7 天内发布更新」，不要选「立即向所有用户发布更新」。

出口合规永远选「否」：`usesNonExemptEncryption=false`。不要问操作者，也不要改成「是」。

| 项 | 值 |
|---|---|
| 名称 | 洋葱学园-AI超级进化 |
| Bundle ID | `com.yangcong345.match` |
| Apple ID | `990959871` |
| 平台 | iOS |
| Jenkins Job | `http://10.8.115.55:8080/view/YCMath_iOS/job/YCMath_AppStore/` |
| 默认分支 | `Releaseing` |
| 停点 | 材料准备完即停。只有用户说「并审核」或「提交审核」才提交审核 |

Skill 目录可共享；**凭据必须本机注入，禁止入库**。复制 `config.example.env` 到 `~/.config/ycmath-ios/appstore-submit.env`（推荐，权限 `600`），或 skill 目录 `config.env`（已 gitignore），或用 `ONION_APPSTORE_CONFIG` 指向其它文件。`ASC_PRIVATE_KEY` 填本机 `.p8` 绝对路径。禁止打印凭据和私钥内容。同事必须在内网才能访问 Jenkins。

用户没给 `x.y.z` 时只问版本号，然后停。给了版本号就先触发 Jenkins 打包，把版本、构建、更新说明、分阶段发布和出口合规都做完。用户没指定分支时，`BRANCH_NAME` 固定用 `Releaseing`。

审核提交由操作者决定：

- 「提审 7.120.0」「提审 7.120.0 并审核」里带「并审核」或「提交审核」：做完材料后执行 `asc review submit`。
- 只说「提审 7.120.0」或没提审核：停在提交审核之前，告诉操作者材料已齐，最后一步由操作者在 App Store Connect 提交。不要自己补「并审核」。

## 步骤

1. 先检测 `asc`。下面两条都没有时，停下来，只提示安装，不要登录、不要触发 Jenkins，也不要用 `brew install asc`：

```bash
command -v asc || test -x "$HOME/.local/bin/asc"
```

提示原文：

```text
未安装 asc。在终端执行：
curl -fsSL https://asccli.sh/install | bash
装好后告诉我，再继续提审。
```

2. `asc auth status`。未登录时执行 `python3 ~/.cursor/skills/onion-appstore-submit/scripts/login_asc.py`。脚本从本机注入的凭据文件和 `ASC_PRIVATE_KEY` 指向的 `.p8` 登录；钥匙串只存在这台 Mac 上，换机器要再登一次。
3. 只触发 Jenkins，不要在这一步干等。商店打包通常要 30–90 分钟：

```bash
python3 ~/.cursor/skills/onion-appstore-submit/scripts/prepare_release.py --version <x.y.z> --trigger-only
```

用户指定了其他分支时才加 `--branch <name>`，默认 `Releaseing`。记下输出里的 `queue_id`。先告诉用户已经触发打包、正在创建商店版本。

4. 马上在 App Store Connect 创建这个版本，不要等 IPA。先查已有版本，取出不是本次版本号的最新一版：

```bash
asc versions list --app "990959871" --platform IOS --output json
```

版本不存在就创建，并把上一版的描述、关键词等文案拷过来，排除 What's New。已存在则跳过，不要改发布方式、版权或审核信息：

```bash
asc versions create \
  --app "990959871" \
  --version "<x.y.z>" \
  --platform IOS \
  --copy-metadata-from "<上一版>" \
  --exclude-fields whatsNew \
  --if-exists skip \
  --output json
```

没有任何上一版时停下来说明，不要空建一个没有文案的版本。记下 `version id`。

5. 后台等待 Jenkins `SUCCESS`。这条命令只轮询构建，最多 2 小时，不下载 IPA。打包没结束就继续等，不要结束任务：

```bash
python3 ~/.cursor/skills/onion-appstore-submit/scripts/prepare_release.py --version <x.y.z> --queue-id <queue_id>
```

构建失败或排队取消时停。记下 `jenkins_build` 和抽中的更新说明。

6. Jenkins 成功后，包会自动出现在 App Store Connect。不要执行 `asc builds upload`，也不要 `asc publish appstore`。用营销版本号找出这次构建：

```bash
asc builds list --app "990959871" --platform IOS --version "<x.y.z>" --sort "-uploadedDate" --limit 5 --output json
```

列表还是空的就隔几分钟再查，Apple 收包可能比 Jenkins 成功晚一段时间。出现多条时用 `uploadedDate` 最新的一条，不要拿更早的旧构建。记下它的 `build number`。处理状态不是 `VALID` 时，挂构建时加 `--wait`。

7. 把这次构建挂到第 4 步的版本上：

```bash
asc versions attach-build \
  --app "990959871" \
  --version "<x.y.z>" \
  --platform IOS \
  --build-number "<BUILD_NUMBER>" \
  --wait \
  --timeout 45m
```

不要用 `--latest`。不要再拷描述、关键词或截图。

挂上之后立刻把出口合规设为否，用这次构建的 build id，不要用 `--latest`：

```bash
asc builds update \
  --build-id "<BUILD_ID>" \
  --uses-non-exempt-encryption=false
```

8. `asc localizations list --version "<VERSION_ID>" --output json`。只对下面这些已经存在的 locale 更新 What's New，九个语言用同一段文案：

`zh-Hans`、`zh-Hant`、`ja`、`fr-CA`、`es-MX`、`en-US`、`en-GB`、`en-AU`、`en-CA`

locale 字符串以 list 返回值为准。每个 locale 只传 `--whats-new`：

```bash
asc localizations update \
  --version "<VERSION_ID>" \
  --locale "<locale>" \
  --whats-new "<抽中的文案>"
```

复制后仍缺某个 locale 时停下来说明，不要新建只有 What's New 的本地化。

9. 打开 7 天分阶段发布。先看现状，没有就创建。不要把状态设成 `COMPLETE`，那是立即向所有用户发布：

```bash
asc versions phased-release view --version-id "<VERSION_ID>" --output json
asc versions phased-release create --version-id "<VERSION_ID>" --output json
```

`create` 不要加 `--state ACTIVE`。已存在则保留，不要删掉重建。

10. `asc validate --app "990959871" --version "<x.y.z>"`。失败就停，不要提交审核。
11. 只有用户这次原话里有「并审核」或「提交审核」时，才提交审核：

```bash
asc review submit --app "990959871" --version "<x.y.z>" --confirm
```

本机 `asc` 没有 `review submit` 时，用 help 里等价的 submissions submit。不要改用 `asc publish appstore` 或 `asc builds upload`，Jenkins 已经传过包。然后 `asc submit status --version-id "<VERSION_ID>"`，确认状态是 `WAITING_FOR_REVIEW`。

没有这两句时，到第 10 步结束。不要调用 `review submit`。

## 回复

```text
版本：<x.y.z>
分支：Releaseing
Jenkins：#<build>
商店构建：<build number>
更新说明：<抽中的原文>
分阶段发布：7 天内发布更新
出口合规：否
审核：<已提交 WAITING_FOR_REVIEW / 未提交，等待操作者>
```
