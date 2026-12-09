# 人工验收

## 前置

- [ ] 本机已注入 GitLab token：`config/gitlab.json`、`~/.config/ycmath-native/ycmath-pod-slave-release/gitlab.json`，或 `export GITLAB_PRIVATE_TOKEN=...`
- [ ] 使用测试仓或可丢弃 tag

## 中学线

- [ ] `/publish-pod` dry-run 计划正确
- [ ] `/publish-pod` `--execute` 打 Tag 且 specs 出现文件
- [ ] 重复 publish 同 tag 失败
- [ ] `/integrate-pod` dry-run / `--execute` 更新 Podfile
- [ ] `/merge-pod` / `/create-pod-branch` 对 1~2 个测试仓串行成功
- [ ] publish `--execute` 中途失败时：到 GitLab 核对子库 podspec / tag / specs（非原子，可能部分完成）后再重试或手工补齐

## 中台 / 教师

- [ ] publish `--line platform` / `teacher` dry-run 指向正确 `specs_id`

## Autopublish

- [ ] dry-run 列出 Podfile 全部 :path 库
- [ ] 历史 Tag 多数为 `7.x.0.N` 的业务库拟版本为当前主工程版本 `.N`
- [ ] 历史 Tag 多数为三段式的业务库基于最新 Tag 升 minor（如 `2.54.1` → `2.55.0`）
- [ ] 单个误发四段号不会覆盖长期使用的三段式版本体系
- [ ] 中台库拟版本与 bump_reason 合理
- [ ] 当前为功能分支时，dry-run 显示 `branch_action=direct_tag`、`publish_branch=<当前分支>`
- [ ] 功能分支 `--execute` 后 Tag 指向该功能分支提交，且未 checkout / merge `main` 或 `master`
- [ ] --execute 后 tag/specs 存在且 Podfile 改为版本号、主工程未自动 commit
