# android-base-info

安卓基础信息目录：供 Multica / Cursor Agent 在分析阶段读取的稳定配置。

## 当前文件

| 文件 | 说明 |
|------|------|
| `repo-registry.yaml` | 洋葱学园 Android 缺陷自动修 · 仓库路由表（主仓 + 25 个 sdk 组件） |

## 约定

- `git` 使用 SSH：`git@gitlab.yc345.tv:android/sdk/<name>.git`
- `name` 与 GitLab 路径最后一段一致（`YC-PLAYER` / `YCDownLoad` 大小写已与 GitLab 对齐）
- 评论补分支格式：`<name>: <branch>`

## 已确认边界

1. **login**：登录业务功能（含一键登录功能）；**yconelogin**：一键登录 SDK 封装层。
2. **srv-web** vs **ycwebview**：分别为新版 web 业务模块 vs 浏览器容器。
3. **om_util / ycutils / ycsystemutil**：缺陷文案通常不点名；靠 Agent 结合堆栈/包名判断。
4. **om-view** vs **ycutilview**：业务 View vs View 工具，边界准确。
5. **ycdiagnosis**：App 状态/质量诊断统计，非学情诊断。
6. Git 路径大小写与 GitLab 一致。
