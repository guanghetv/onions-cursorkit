# 操作步骤

脚本权威行为见 [pipeline.md](pipeline.md)。

## Jenkins

- 正式包：https://jenkins-oh.yc345.tv/view/%E6%9E%84%E5%BB%BASDK/job/har-release/
- 调试包：同 View 下的 `har-debug`（名称以 Jenkins 为准，可用 `JENKINS_OH_DEBUG_JOB`）
- 源：`android_ci` / `yc_harmony` 的 `ycmath_har_release.jenkinsfile`、`ycmath_har_debug.jenkinsfile`

**鉴权**：复制 `config/jenkins.json.example` 为 `config/jenkins.json`，或设置 `JENKINS_OH_USER` / `JENKINS_OH_TOKEN`。POST 前取 crumb。查/建 Tag 另需 `config/gitlab.json` 或 `GITLAB_PRIVATE_TOKEN`。

API Token 不在 `har-release` 任务页。登录后打开：

1. 右上角自己的用户名 → 左侧 **Security**（有的版本仍叫 **Configure**）
2. 或直接访问 `https://jenkins-oh.yc345.tv/user/<你的用户ID>/security`，以及 `https://jenkins-oh.yc345.tv/me/configure`
3. 找到 **API Token** → **Add new Token** → 生成后立刻复制（只显示一次）

`JENKINS_OH_USER` 填登录 ID（邮箱则用 `@` 前的部分，以 Jenkins 右上角为准），不要填显示名。若页面没有 Add new Token，需要管理员开权限，或请管理员给你发一个本人账号的 Token。

## 斜杠命令

```text
/hm-har-release  <库>  <Tag>     # 正式包；没有该 Tag 则基于 master/main 创建后再构建
/hm-har-release  <库>            # 正式包，GitLab 最新已有合法正式 Tag
/hm-har-release  添加一个库  <库>  <GitLab地址>  [Tag]
                               # 库表 + Jenkins 映射 + 补发版文件；无 Tag 且零 Tag 则第一包
/hm-har-debug    <库>  <分支>    # 调试包；分支可写 testskill，没有则试 feat/testskill
```

1. 分清正式包还是调试包。不要用 Tag 去打调试任务，也不要用分支去打正式任务。
2. 确认库名能解析到 `libraries.json`。用户说「preference」不要发成 `ycpreferences`。未知库名且给了 GitLab 地址 → 走新库接入，不要只列清单。
3. 正式包：指定 Tag 时，没有则从 **master/main** 对齐 `oh-package.json5` / `README.md` / `CHANGELOG.md` 后创建 Tag，再构建。缺 `build.config` 时按模块目录推断并创建。省略 Tag 则只用已有最新合法正式 Tag。**新库接入且远程零 Tag** 时打第一包 `TAG_V{version}`。`MASTER_CHECK` 默认「是」。回复必须写出实际 Tag、是否新建、是否写库表/Jenkinsfile。
4. 调试包：确认远程 **分支存在**，且 version 第三位不是 0。
5. dry-run 打印 `gitlab` clone 地址，用户确认后再 `--execute`。
6. 把 queue / job URL 给用户。成败看控制台和飞书，不要假设已经 `ohpm publish` 成功。

## 库名

解析顺序：官方名 → 忽略大小写 → `aliases`。没有就列出清单。

`demo` 对应 `harmony/publish_demo`。下拉文案里的「手动填写」在 Jenkinsfile 里不存在。
