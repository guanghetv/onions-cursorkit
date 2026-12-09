---
name: cb-cli
description: 操作课程内容后台。查询或构造日常练习、系统课、专项课、试卷、作业、备考工具和习题时使用 cb-cli。
---

# cb-cli

课程内容（course-builder）入口。命令名是 `cb-cli`。

## 何时使用

要查或改课程树、知识点、习题、试卷、作业、专项课、备考工具时进入本技能。账号、权益和与课程内容无关的数据仍走 `testdata-cli`。

## 入口

先看 `cb-cli --help` 和对应业务组的 `--help`。写入分两种：直接 `cb-cli <domain> <command>` 会写完并发布；`cb-cli draft <domain> <command>` 只写草稿，同一批结束后再 `cb-cli publish <domain> --yes`。具体参数和回扫后续写入本文件和 `references/`。

## 结果

以命令回扫到的 build 侧实体为准。草稿命令成功只说明 build 侧已写入，对外可读要等对应的 `publish` 完成。
