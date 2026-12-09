---
name: android-jenkins-build
description: >
  Android Jenkins 打包技能。当用户说"打包 vX.X.X"（如"打包 v7.108.0"）时触发。
  自动将 jenk_A_Gray.py 中的 BRANCH_TAG_NAME 版本号修改为指定版本，然后执行脚本触发 Jenkins 测试包构建。
agent_created: true
---

# Jenkins Android 打包技能

## 用途

当用户说"打包 vX.X.X"（如"打包 v7.108.0"、"打包 7.108.0"）时，自动：
1. 将技能内置脚本 `scripts/jenk_A_Gray.py` 中的 `BRANCH_TAG_NAME` 修改为目标版本
2. 执行该脚本，触发 Jenkins 构建

> **说明**：本 Skill 维护于 `YC-Android_Skill/skills/android-jenkins-build`，安装后位于 `~/.cursor/skills/android-jenkins-build`。打包脚本保存在 `scripts/jenk_A_Gray.py`，原始文件 `/Users/yueshuai/workspace/work/jenk_A_Gray.py` 保留不动、不会被修改。

## 触发条件

用户输入中包含以下模式之一：
- `打包 vX.X.X`
- `打包 X.X.X`
- `构建 vX.X.X`
- `Jenkins 打包`

## 执行步骤

### 第一步：提取版本号

从用户输入中提取版本号（如 `v7.108.0`）。若用户输入的版本号没有 `v` 前缀，自动补全。

### 第二步：执行打包脚本

使用技能内置入口脚本 `scripts/run_build.py` 执行：

```bash
python3 ~/.cursor/skills/android-jenkins-build/scripts/run_build.py <版本号>
```

示例：
```bash
python3 ~/.cursor/skills/android-jenkins-build/scripts/run_build.py v7.108.0
```

脚本会自动：
- 读取技能目录内的 `scripts/jenk_A_Gray.py`
- 将 `BRANCH_TAG_NAME` 替换为目标版本号（修改技能内脚本，原始文件不受影响）
- 执行脚本触发 Jenkins 构建
- 输出实时构建状态

### 第三步：反馈结果

向用户报告构建触发结果，包括：
- 修改后的版本号
- Jenkins 构建编号（若脚本输出包含）
- 构建最终结果（SUCCESS / FAILURE）

## 注意事项

- 打包脚本完整保存在 `~/.cursor/skills/android-jenkins-build/scripts/jenk_A_Gray.py`
- 每次打包后技能内脚本的 `BRANCH_TAG_NAME` 会保留为最后一次使用的版本号
- Jenkins 服务器地址：`https://jenkins.yc345.tv`
- Jenkins 任务名：`BAIDU_OM_Android_CI_Line1`
- 构建类型：灰度测试包（testonline）
- 如遇网络连接失败，检查是否在内网环境下
