# GitLab MR 创建

仓库在 `gitlab.yc345.tv`。本机可能没有 `glab`，按下列优先级创建 MR。

## Target 分支

| 仓库类型 | MR target |
|----------|-----------|
| 主工程（YCMath / Teacher / School） | `preRelease` |
| YCLibrary 子库 | 与建分支基线相同（`master` 或 `main`） |

## 方式 1：先 push 分支，再用 API / 网页写描述（推荐）

push options 里的 `merge_request.description` 容易把 `%0A` 原样显示，**不要**用 push options 写长描述。

```bash
git push -u origin HEAD \
  -o merge_request.create \
  -o merge_request.target=preRelease \
  -o merge_request.title="fix(<scope>): <摘要> (Meegle <id>)"
```

然后用 GitLab API 或网页把描述更新为下方模板（去掉 Draft）。

## 方式 2：glab（若已安装并登录）

```bash
glab mr create --target-branch preRelease --title "..." --description "$(cat mr.md)" --push=false
```

## 方式 3：浏览器链接兜底

`https://gitlab.yc345.tv/<group>/<repo>/-/merge_requests/new?merge_request[source_branch]=<branch>&merge_request[target_branch]=preRelease`

## MR 正文模板（必用）

标题：`fix(<lowercase-scope>): <一句话> (Meegle <id>)`  
正文：

```markdown
## Bug 地址

- Meegle：https://project.feishu.cn/<simple_name>/issue/detail/<id>
- 缺陷 ID：`<id>`
- 标题：<缺陷完整标题>
- App：<App_name>（<仓库名>）
- 规划迭代：`<x.y.z>`

## Bug 原因

<一句话说明为何出错 / 与预期差异>

| 项 | 内容 |
|----|------|
| 复现步骤 | <步骤> |
| 实际结果 | <实际> |
| 预期结果 | <预期> |

## Bug 修复方式

<一句话说明怎么修>

**改动文件：**

1. `<path>` — <改了什么>
2. …

**分支：** `<fix/...>` → `<target>`

## 验证计划

- [ ] <按复现步骤验证>
- [ ] <预期结果确认>
```

## 注意

- 禁止 `--force` 推送；commitlint 的 scope 必须小写。
- 不要把 private Pod source 账号写进 MR 描述。
- 创建失败时在汇总标「失败」并保留已 push 的分支名。
