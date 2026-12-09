# 本地缺失时从 GitLab 克隆

本 skill 可能被不同同学使用。本地没有主工程/子库时，**不要停止**，按本节从 GitLab 下载后再继续修复。

## GitLab 组（权威来源）

| 组 | URL | 典型内容 |
|----|-----|----------|
| ios | https://gitlab.yc345.tv/ios | 学生端主工程、中台 Pod、业务组件、Specs |
| teacher/iOS | https://gitlab.yc345.tv/teacher/iOS | 教师端、合作校主工程及教师私有库 |

克隆一律优先 SSH：`git@gitlab.yc345.tv:<path>.git`（需本机已配置 GitLab SSH）。HTTPS 亦可：`https://gitlab.yc345.tv/<path>.git`。

## 本地根目录解析

按优先级（高 → 低）决定落盘路径：

1. 当前对话用户明确指定
2. skill 根目录 [`config.local.json`](../config.local.json) 的 `ios_root` / `yclibrary_root`（详见 [config.md](config.md)）
3. 环境变量：`IOS_ROOT`、`YCLIBRARY_ROOT`
4. 默认：`$HOME/Desktop/iOS`、`$HOME/Desktop/YCLibrary`

支持 `~` 展开。若默认目录不存在则 `mkdir -p` 创建。不要假设每个人都是 `/Users/yangcong/...`。

## 主工程克隆 URL

| App_name | 本地目录 | clone |
|----------|----------|-------|
| 洋葱学园 | `$IOS_ROOT/YCMath-iOS` | `git@gitlab.yc345.tv:ios/apps/YCMath-iOS.git` |
| 教师版 | `$IOS_ROOT/onionTeacher-iOS` | `git@gitlab.yc345.tv:teacher/iOS/onionTeacher-iOS.git` |
| 合作校 | `$IOS_ROOT/onionschool-ios` | `git@gitlab.yc345.tv:teacher/iOS/onionschool-ios.git` |

```bash
mkdir -p "$IOS_ROOT"
git clone git@gitlab.yc345.tv:ios/apps/YCMath-iOS.git "$IOS_ROOT/YCMath-iOS"
# 克隆后立刻切到基线再拉最新
cd "$IOS_ROOT/YCMath-iOS" && git fetch origin && git checkout preRelease && git pull origin preRelease
```

## 子库克隆

1. 先查 [clone-urls.tsv](clone-urls.tsv)（本地目录名 → SSH URL）。
2. 命中则：

```bash
mkdir -p "$YCLIBRARY_ROOT"
git clone <ssh-url> "$YCLIBRARY_ROOT/<DirName>"
cd "$YCLIBRARY_ROOT/<DirName>"
git fetch origin
# 基线 master，否则 main
git checkout master 2>/dev/null || git checkout main
git pull
```

3. **表中没有**时，在两个组内检索（任选可用方式）：

```bash
# 需要 GITLAB_TOKEN 或已登录 glab 时
# 组路径：ios 与 teacher/iOS
curl --header "PRIVATE-TOKEN: $GITLAB_TOKEN" \
  "https://gitlab.yc345.tv/api/v4/groups/ios/projects?search=<PodName>&include_subgroups=true&per_page=20"
curl --header "PRIVATE-TOKEN: $GITLAB_TOKEN" \
  "https://gitlab.yc345.tv/api/v4/groups/teacher%2FiOS/projects?search=<PodName>&include_subgroups=true&per_page=20"
```

或打开组页在网页搜索项目名，再 clone。

4. 仍找不到 → 询问用户项目路径（必须落在上述两组或其子组），**禁止编造 URL**。

## 已存在但非 git / 损坏

若目录存在但没有 `.git`，或 `git status` 失败：不要覆盖删除。改用旁路目录（如 `YCMath-iOS-skill`）克隆，或请用户确认后再处理。

## 权限与网络

- clone/fetch/push 需 `required_permissions: ["all"]`（或至少 network + git_write）。
- SSH 失败时提示检查 `ssh -T git@gitlab.yc345.tv`，不要把 private token 写进 skill 或提交。
