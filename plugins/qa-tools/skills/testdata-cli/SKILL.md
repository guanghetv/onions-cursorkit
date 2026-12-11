---
name: testdata-cli
description: 用 testdata-cli 按业务意图查询或构造测试数据。命令不存在、需要安装 @guanghe-pub/testdata-cli、首次 init，或在测试/预发写入时使用。页面上已经看得见的名称不为此调用。
---

# testdata-cli

通用测试数据命令行。命令名是 `testdata-cli`，包名是 `@guanghe-pub/testdata-cli`。它调用本机的 `cb-cli`、`onion-cli`、CodeWiki 和已登记 HTTP，自己不内置业务命令。

Web 执行器里的内容和账号按执行器规范直接用 `cb-cli`、`onion-cli`，不经过本命令。

## 何时使用

要用一句话查询或构造账号、权益、课程内容、配置或接口事实时进入本技能。页面、任务或上一跳回执里已经有的名称直接使用。先完成本文件的安装和 init。

## 安装

需要 Node.js 18 或以上。先检测命令：

```bash
command -v testdata-cli && testdata-cli --version
```

没有 `testdata-cli` 时停在安装，先执行：

```bash
npm install -g @guanghe-pub/testdata-cli --registry=https://npm.yc345.tv/
testdata-cli init --name "<本人姓名>"
```

`cb-cli` 和 `onion-cli` 要单独安装，testdata 不会在安装时下载它们。最低版本是 `onion-cli` 0.3.15、`cb-cli` 0.2.6。三个包可以一次装上：

```bash
npm install -g @guanghe-pub/onion-cli @guanghe-pub/cb-cli @guanghe-pub/testdata-cli --registry=https://npm.yc345.tv/
```

装完再跑 `testdata-cli --version` 和 `testdata-cli --help`。本机 `~/.testdata/binaries.env` 不放进仓库。

## 使用规范

- `--env` 只用 `test` 或 `stage`。写入必须同时带 `--write` 和 `--reason`。
- 一次 `prepare` 交一个业务意图。结构化请求用 `--request-json`，把对象类型、约束和要返回的字段放进 `requirements`。
- 用例编号、上一次失败说明和本地文件路径留在执行记录里，不写进 `--request`。
- 返回的是这次真实调用的结果卡。命中已有方法后会重新调用工具，不把历史业务结果当成本次数据。
- `delivery.ready` 为 false 时，已就绪的单项可以交给下一步；下一次只补还没就绪的对象。卡片已经说明对象不存在、无权限或通道拒绝时，停止再调这一项。
- 未通过审核的 `data.objects` 不能直接拿去执行。写入结果未知时只回读，不自动重发。
- 本命令不负责恢复、清理或用例收尾。

## 命令入口

参数以当前 `testdata-cli <command> --help` 为准。

| 要做的事 | 入口 |
| --- | --- |
| 首次登记姓名和团队共享库 | `testdata-cli init` |
| 按意图查询或构造 | `testdata-cli prepare` |
| 异步准备：提交、运行、查看、等待、取消 | `testdata-cli job` |
| 统一意图匹配并交付 | `testdata-cli query` |
| 看当前通道和能力指纹 | `testdata-cli capabilities` |
| 查看或撤销已保存的方法 | `testdata-cli methods` |
| 连接 CodeWiki | `testdata-cli codewiki` |
| 直接执行一条 onion-cli 或 cb-cli 命令 | `testdata-cli run` |
| 调用已登记站点的 HTTP 接口 | `testdata-cli http` |
| 按成员页增删权限 | `testdata-cli member-permission` |
| 团队方法库的同步与发布 | `testdata-cli registry` |
| 安装或查看本 CLI 自带的宿主技能 | `testdata-cli skill` |
| 检查结果卡 | `testdata-cli check-card` |

## 结果

消费 `delivery.contract=requirement-delivery-v1`。`data.objects` 是本次选中的真实响应。`data.requirementResults.<id>.ready` 为 true 的对象才能交给后续步骤。
