---
name: cb-cli
description: 用 cb-cli 查询或构造 course-builder 课程内容。覆盖 --help 中的全部业务组：日常练习、系统课、专项课、试卷、作业、备考工具、先测后学、精测点、学案、习题、视频，以及草稿发布和接口透传。命令不存在、需要安装 @guanghe-pub/cb-cli、登录，或确认测试/预发环境时使用。
---

# cb-cli

课程内容（course-builder）命令行。命令名是 `cb-cli`，包名是 `@guanghe-pub/cb-cli`。账号、权益以及和课程内容无关的数据走 `testdata-cli`。

## 何时使用

要查或改 course-builder 里的课程内容时进入本技能。能力以下面的命令表为准，表内每一组的参数再看 `cb-cli <command> --help`。先完成本文件的安装和登录。

## 安装

需要 Node.js 18 或以上。先检测命令：

```bash
command -v cb-cli && cb-cli --version
```

没有 `cb-cli` 时停在安装，先执行：

```bash
npm install -g @guanghe-pub/cb-cli --registry=https://npm.yc345.tv/
```

私服只配一次时，之后可以不带 `--registry`：

```bash
npm config set @guanghe-pub:registry https://npm.yc345.tv
npm install -g @guanghe-pub/cb-cli
```

装完再跑 `cb-cli --version` 和 `cb-cli --help`。公共 npm 源会返回 `404 not found`，这是源地址不对，把 registry 改到 `https://npm.yc345.tv` 再装。

登录复用 `onion-cli`。本机没有 `onion-cli` 时用同一私服安装：

```bash
command -v onion-cli || npm install -g @guanghe-pub/onion-cli --registry=https://npm.yc345.tv/
```

## 登录与环境

```bash
onion-cli auth login
cb-cli auth status
```

`cb-cli auth status` 里的 `env` 和 `baseHost` 必须是测试 `test` 或预发 `stage`，再执行查询或写入。`onion-cli auth login` 选哪个环境，`cb-cli` 就跟到哪个环境。

写入只发生在测试和预发。线上凭证、线上用户标识和线上业务数据不写入仓库、日志或报告。

## 调用

参数以当前帮助为准，不凭记忆拼字段：

```bash
cb-cli --help
cb-cli <domain> --help
```

| 要做的事 | 入口 |
| --- | --- |
| 确认登录和环境 | `cb-cli auth` |
| 只写草稿，不自动发布 | `cb-cli draft` |
| 发布草稿 | `cb-cli publish` |
| 按名称复用已有课或题，没有则创建 | `cb-cli ensure` |
| 已有 id 的读侧检查 | `cb-cli ready` |
| 看后台路径、关键 id 和读侧数量 | `cb-cli inspect` |
| 只读连通性 | `cb-cli doctor` |
| 学段、学科、版本、册别 | `cb-cli cvs` |
| 章节树 | `cb-cli chapter` |
| 知识点 | `cb-cli topic` |
| 习题 | `cb-cli problem` |
| 上传图片或音频，拿可用 URL | `cb-cli upload` |
| 读或改任意节点属性，含发布状态 | `cb-cli node` |
| 视频 | `cb-cli video` |
| 体检表 | `cb-cli check-table` |
| 题型 | `cb-cli review` |
| 版本题组、变式题组 | `cb-cli group` |
| 日常练习 | `cb-cli training` |
| 系统课 | `cb-cli course` |
| 试卷 | `cb-cli paper` |
| 专项课 | `cb-cli special` |
| 备考工具。用户说的考前突击走这里 | `cb-cli exam-tools` |
| 先测后学、新中考 | `cb-cli before-learn` |
| 作业 | `cb-cli homework` |
| 精测点、AI 精准学 | `cb-cli refined` |
| 学案 | `cb-cli plan` |
| 章节测 | `cb-cli chapter-review` |
| 置顶笔记 | `cb-cli top-notes` |
| 学习任务（仅查询） | `cb-cli learning-task` |
| 知识图谱（仅查询） | `cb-cli topic-chart` |
| 学习机 | `cb-cli learn-machine` |
| 记忆模块（仅查询） | `cb-cli memory-module` |
| 学习笔记（仅查询） | `cb-cli learning-note` |
| 教学节点图（仅查询） | `cb-cli teaching-node-chart` |
| 背单词 | `cb-cli recite` |
| 按 proto 清单找并调用接口 | `cb-cli api` |
| 未封装接口透传 | `cb-cli raw` |

一次完整交付用 `cb-cli <domain> <command>`，写完会回扫并发布。同一批多次修改用草稿，最后发布一次：

```bash
cb-cli draft <domain> <command> ... --yes
cb-cli publish <domain> --yes
```

`cb-cli draft --help` 列出支持草稿的命令。草稿成功只表示 build 侧已写入。对外可读要等对应的 `publish` 完成。

写命令带 `--yes`。字段以该业务命令的 `--help` 为准。读接口和排查可以用 `cb-cli api`、`cb-cli raw`。

## 结果

写完按命令回扫 build 侧实体，核对关键字段和绑定关系。发布完成后再看对外读侧。`publish` 按业务区分，可能带出同服务里其他待发布草稿，批次边界由调用方控制。
