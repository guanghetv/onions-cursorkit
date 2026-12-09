# Jenkinsfile 行为（android_ci / yc_harmony）

源文件（不要把仓库里的 token / webhook 抄进 skill）：

- 正式包：https://gitlab.yc345.tv/android/android_ci/-/blob/yc_harmony/ycmath_har_release.jenkinsfile
- 调试包：https://gitlab.yc345.tv/android/android_ci/-/blob/yc_harmony/ycmath_har_debug.jenkinsfile

Jenkins 只负责触发；真正 clone / 校验 / `hvigorw assembleHar` / `ohpm publish` 都在上述脚本里。

## 两套任务

| | 正式包 `har-release` | 调试包 `har-debug` |
|--|--|--|
| 脚本 | `ycmath_har_release.jenkinsfile` | `ycmath_har_debug.jenkinsfile` |
| 检出 | `refs/tags/${TAG_NAME}` | 先拉 `main`/`master`，再 `checkout origin/${BRANCH_NAME}` |
| 参数 | `REGISTRY_SELECT` `TAG_NAME` `MASTER_CHECK` `REMARK` | `REGISTRY_SELECT` `BRANCH_NAME` `REMARK` |
| 版本（读 `oh-package.json5`） | 必须 `x.y.z` 且 **第三位是 0** | 必须 `x.y.z` 且 **第三位不能是 0** |
| 额外校验 | Tag 含 master/main；`CHANGELOG.md` 含版本；`@yangcong` 依赖第三位必须是 0 | 无 CHANGELOG / 无正式依赖扫描 |

下拉文案写了「手动填写」，但 `parameters.choice` **没有**该选项。未命中 `getHarmonyGitlabProjectPath` 会直接 `error('gitUrl 不合法')`。

`REMARK` 在表单里存在，成功飞书卡片目前只 @发起人，没有把备注拼进 JSON。

## 仓库映射

`clone` 地址：`https://gitlab.yc345.tv/${gitlab_path}.git`，凭证 `gitlab-robot`。

`switchConfig` 的 Git 路径是 `harmony/features/SwitchConfig`（S 大写），Choice 名仍是 `switchConfig`。

正式包 Jenkinsfile 的 `switch` **没有** `ycbridge` / `ycpreferences` / `ycrustlib`。这三项在下拉里，但走 `har-release` 会在「拉取代码」失败。调试包有这三项映射。发正式包时要先停并说明，不要盲触。

完整表见 `config/libraries.json` 的 `gitlab_path` / `release_mapped`。

## 流水线阶段（正式包）

1. 清理缓存 `deleteDir()`
2. 按 Tag clone
3. `MASTER_CHECK=是`：Tag 的历史里必须包含 `origin/master` 或 `origin/main` 的当前 commit
4. 读根目录 `build.config` 的 `BUILD_MODULE`（逗号分隔模块目录）
5. 每个模块要有 `oh-package.json5`、`CHANGELOG.md`；各模块 version 必须相同
6. 同仓兄弟依赖版本必须等于本次 version
7. `ohpm install` 前把同仓依赖改成 `file:../模块`，装完再改回版本号
8. 锁文件里非同仓的 `@yangcong*` 第三位必须是 0（禁止依赖调试 HAR）
9. `hvigorw clean` 一次，再按模块 `assembleHar`，全部成功后才 `ohpm publish`
10. 飞书通知（成功/失败）

调试包跳过 3、CHANGELOG、`@yangcong` 正式依赖扫描；版本第三位禁止为 0。

省略分支时，skill 会先在 GitLab 把模块 `oh-package.json5` / `README.md` / `CHANGELOG.md` 第三位 +1 再触发本任务；Jenkins 本身不负责改这些文件。

## 触发前应对用户说明的失败点

正式包常见：

- Tag 不存在
- Tag 不含 master/main 最新提交
- `oh-package.json5` 第三位不是 0，或各模块版本不一致
- CHANGELOG 没有该版本
- 依赖了调试 HAR（第三位非 0 的 `@yangcong` 包）
- `ycbridge` / `ycpreferences` / `ycrustlib` 未写入正式包 `switch`

调试包常见：

- 远程没有该分支
- 版本第三位是 0（脚本认为这是正式号，拒绝打测试包）
