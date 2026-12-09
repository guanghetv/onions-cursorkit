# 调试包操作

脚本权威行为见 [pipeline.md](pipeline.md)。

## 斜杠命令

```text
/hm-har-debug  <库>  <分支>     # 指定分支，不改版本文件
/hm-har-debug  <库>            # 最新 commit 所在分支 → 升版 → 打包
```

指定分支可写 `feat/testskill`，也可写 `testskill`（没有则试 `feat/testskill`）。

省略分支：GitLab `sort=updated_desc` 取最新分支。若是 `master`/`main`，工作分支为 `feat/har-debug`（从该 commit 重建后提交升版）。改写每个 `BUILD_MODULE` 下的 `oh-package.json5`、`README.md`、`CHANGELOG.md`（第三位 +1）。

## Jenkins

任务名默认 `har-debug`。鉴权：本 skill 的 `config/jenkins.json`，或 `JENKINS_OH_USER` / `JENKINS_OH_TOKEN`。

省略分支还需要 `config/gitlab.json`（见 `gitlab.json.example`）或 `GITLAB_PRIVATE_TOKEN`，且 token 要能 **push**。

API Token：右上角用户名 → **Security** / **Configure**，或 `/me/configure`。

## 步骤

1. 指定分支：确认远程存在；省略分支：先 dry-run 看工作分支和升版计划
2. 各模块 `oh-package.json5` 第三位不是 0，且版本一致（自动升版会保证）
3. 跑本 skill 的 `scripts/har_debug.py`（先 dry-run）
4. `--execute` 后把 job URL 给用户；成败看控制台和飞书
