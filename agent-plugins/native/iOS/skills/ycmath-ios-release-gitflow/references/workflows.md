# 可执行工作流

执行任一步前先完成 `SKILL.md`「执行前门禁」。`VER` 默认由检测脚本生成；仅当用户在「开启新版本」中显式给出 `x.y.z` 时改用指定值。除 HotFix 回灌 `preRelease` 外，默认不创建 MR。

流程图对照：[gitflow-diagram.png](gitflow-diagram.png)。

---

## A. `/dev-ycgitflow`

```bash
git fetch origin
VER="$(python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/detect_version.py)"
git checkout preRelease && git pull origin preRelease
git checkout -b "dev/${VER}"
git push -u origin "dev/${VER}"
```

---

## B. `/feat-ycgitflow <slug>`

```bash
git fetch origin
VER="$(python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/detect_version.py)"
git checkout "dev/${VER}" 2>/dev/null || git checkout preRelease
git pull
git checkout -b "feat/${VER}/${SLUG}"
git push -u origin "feat/${VER}/${SLUG}"
```

`dev/${VER}` 不存在时用 `preRelease`，并说明。

---

## C. Feature → Develop → PreRelease

按需 merge；常见也可 `feat` → `preRelease`（用户指定走 MR 时只帮写说明，不擅自推）。

---

## D. `/release-ycgitflow`

```bash
git fetch origin
VER="$(python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/detect_version.py --ref origin/preRelease)"
git checkout Releaseing && git pull origin Releaseing
git merge --no-ff preRelease
git push origin Releaseing
# push 成功后再通知（失败不回滚）
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/notify_release.py \
  --version "${VER}" || echo "飞书通知失败（不回滚）"
# push 成功后自动开启下一版本（场景 H，无参数 = next-minor）
# 详见下方「H. 开启新版本」；失败不回滚本次 Releaseing 合入
```

随后**必须**按场景 H 执行 `/start-version-ycgitflow`（不带版本参数）：

1. `checkout/pull preRelease`
2. `NEXT="$(detect_version.py --ref origin/preRelease --next-minor)"`
3. `bump_version.py --to "${NEXT}"` → commit → `push origin preRelease`
4. push 成功后：`notify_release.py --event start-version --version "${NEXT}"`

通知使用飞书文本消息：

```text
@所有人 <VER>版本代码 已经合入到 Releaseing 分支功能
```

- `@所有人` 由 payload 的 `<at user_id="all">所有人</at>` 实现，不发普通文本占位。
- Webhook 默认使用脚本内置地址；可用 `--webhook` / `YCMATH_RELEASE_FEISHU_WEBHOOK` 覆盖。
- **只在 push 成功后通知**。通知失败不回滚已完成的 merge/push；回复「代码已推送，飞书通知失败」，且不自动重复发送。
- **push 成功后自动跑场景 H**；start-version 失败时单独报错，不回滚 Releaseing。

---

## E. `/tag-ycgitflow`

先判断当前分支：

```bash
git fetch origin
CUR="$(git branch --show-current)"
```

### E1. 常规发版（当前不是 `hotfix/*`）

```bash
VER="$(python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/detect_version.py --ref origin/Releaseing)"
git checkout onionMaster && git pull origin onionMaster
git merge --no-ff Releaseing
git push origin onionMaster
git tag "${VER}" && git push origin "${VER}"

# 打 Tag 后：若 onionMaster 相对 preRelease 有未合入提交，再回灌；否则跳过
git fetch origin
AHEAD="$(git rev-list --count origin/preRelease..origin/onionMaster)"
if [ "${AHEAD}" -gt 0 ]; then
  git checkout preRelease && git pull origin preRelease
  git checkout -b "chore/backport-${VER}"
  git merge --no-ff onionMaster
  git push -u origin "chore/backport-${VER}" \
    -o merge_request.create \
    -o merge_request.target=preRelease \
    -o merge_request.title="chore: 🎸 ${VER} 发版后回灌 preRelease"
else
  echo "onionMaster 相对 preRelease 无新增提交，跳过回灌"
fi
```

若 push options 创建 MR 失败，用 GitLab Web/`glab` 补开并贴出链接。

### E2. HotFix 上线（当前分支匹配 `hotfix/<x.y.z>`）

```bash
HOT="${CUR#hotfix/}"   # 或 detect_version.py（工作区 / 当前分支）
# 1) hotfix → onionMaster
git checkout onionMaster && git pull origin onionMaster
git merge --no-ff "${CUR}"
git push origin onionMaster
# 2) 打 Tag
git tag "${HOT}" && git push origin "${HOT}"
# 3) 反向合入 preRelease：开分支 + 提 MR（不直接推 preRelease）
git checkout preRelease && git pull origin preRelease
git checkout -b "chore/backport-${HOT}"
git merge --no-ff onionMaster
git push -u origin "chore/backport-${HOT}" \
  -o merge_request.create \
  -o merge_request.target=preRelease \
  -o merge_request.title="chore: 🎸 HotFix ${HOT} 回灌 preRelease"
```

若 push options 创建 MR 失败，用 GitLab Web/`glab` 补开：`chore/backport-${HOT}` → `preRelease`，并贴出 MR 链接。

---

## F. `/hotfix-ycgitflow`

```bash
git fetch origin
BASE="$(python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/detect_version.py --ref origin/onionMaster)"
HOT="$(python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/detect_version.py --ref origin/onionMaster --next-hotfix)"
git ls-remote --exit-code --heads origin "hotfix/${HOT}" && exit 1
git ls-remote --exit-code --tags origin "refs/tags/${HOT}" && exit 1
git checkout onionMaster && git pull origin onionMaster
git checkout -b "hotfix/${HOT}" "${BASE}"
git push -u origin "hotfix/${HOT}"
# 修完后在 hotfix 分支执行 /tag-ycgitflow（走 E2）
```

---

## G. 版本号 bump（局部 / 同步）

用 `scripts/bump_version.py --to <VER>` 改写 `YCMath-iOS.xcodeproj/project.pbxproj` 中的三段式 `MARKETING_VERSION`。

**MUST**：只替换 `x.y.z`，后缀原样保留（不同 target 功能不同）。例：`7.116.0-ED` → `7.117.0-ED`。`1.0` 等非三段式占位 **不改**。Info.plist 使用 `$(MARKETING_VERSION)`，无需改。

开启新迭代请走场景 H，不要只用 G。

---

## H. 开启新版本（直接推 preRelease，不创建 MR）

命令：`/start-version-ycgitflow` 或 `/start-version-ycgitflow x.y.z`。

1. 门禁：工作区干净；`git fetch origin`。
2. 确定 `VER`：
   - 用户指定了 `x.y.z` → 直接用；
   - 未指定 →  
     `VER="$(python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/detect_version.py --ref origin/preRelease --next-minor)"`
     （例：`7.115.0` → `7.116.0`）。
3. 检出并更新主干：

```bash
git checkout preRelease
git pull origin preRelease
CUR="$(python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/detect_version.py)"
```

4. **指定版本且已是目标版本**：若用户指定了 `VER` 且 `CUR == VER`，跳过 bump/commit/push，只发飞书后结束：

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/notify_release.py \
  --event start-version \
  --version "${VER}" || echo "飞书通知失败（版本未变）"
# 回复：版本已是 <VER>，已跳过改号/推送，飞书通知结果
```

（未指定版本走 next-minor 时不会出现 `CUR == VER`。）

5. 否则改写三段式版本（后缀保留，`--to` 只传 `x.y.z`）：

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/bump_version.py --to "${VER}"
# 例：7.116.0-ED → 7.117.0-ED；1.0 不动
```

6. 提交并推送（**不创建 MR**），成功后再通知：

```bash
git add YCMath-iOS.xcodeproj/project.pbxproj
git commit -m "$(cat <<EOF
feat: 🎸 修改版本号为${VER}

EOF
)"
git push origin preRelease

python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-release-gitflow/scripts/notify_release.py \
  --event start-version \
  --version "${VER}" || echo "飞书通知失败（不回滚）"
```

通知文案：

```text
preRelease 已经升级为新版本 <VER>
```

- 正常路径：**只在 push 成功后通知**。通知失败不回滚已完成的 bump/commit/push；回复「代码已推送，飞书通知失败」，且不自动重复发送。
- 已是目标版本：跳过推送，直接通知；通知失败回复「版本未变，飞书通知失败」。

7. 回复：检测版本、来源（用户指定 / preRelease next-minor）、已推送或已跳过、飞书通知结果。

---

## 冲突与失败处理

| 情况 | 处理 |
|------|------|
| 工作区不干净 | 停止，请用户 stash/commit |
| merge 冲突 | 停在冲突状态，列出文件；不擅自取 theirs/ours，除非用户指定 |
| 远程分支不存在 | 创建并 `-u` 推送，或请用户确认是否改名 |
| Tag 已存在 | 停止；禁止默认覆盖；仅用户明确要求后才讨论是否删建 |
| 自动检测到多个版本 | 停止并展示候选值，此时才询问用户 |
| 用户未提供版本号 | 正常；开启新版本走 `--next-minor`，其它场景从对应 ref 检测 |
| 用户只问流程不问执行 | 只讲解，不跑写操作 |

---

## 最小检查清单（发版日）

```text
- [ ] preRelease 含本迭代全部待上线改动
- [ ] MARKETING_VERSION 已 bump 到目标 VER（含后缀配置）
- [ ] Releaseing 已合并发版内容并推送
- [ ] 提审通过后 onionMaster 已合并
- [ ] Tag VER 已推送
- [ ] 若有 HotFix：已回灌 preRelease
```
