# install-script-framework Specification

## Purpose

记录已退役的 `install/` 脚本框架。本仓库只通过插件市场分发。

## Requirements

### Requirement: 不再维护 install 脚本框架

系统不再提供 `install/<tool>` 命令行安装框架。

#### Scenario: 分发方式

- **WHEN** 需要把本仓库能力交给使用者
- **THEN** 使用各端插件市场或 `packaging/` 生成的插件目录
- **AND** 仓库中不存在 `install/`
