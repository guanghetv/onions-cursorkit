# qa-tools

测试工具插件。接口自动化、Web 自动化、App 自动化，以及三端共用的命令行，都放在本插件的 `skills/` 下。

`workspace-specflow` 继续负责测试 spec、XMind 和 Case Flow 上传。本插件负责调用测试工具。

| 目录 | 覆盖 |
| --- | --- |
| `skills/testdata-cli` | 共用：查询和构造测试数据 |
| `skills/cb-cli` | 课程内容：查询和构造 course-builder 数据 |
| `skills/api-automation` | 接口自动化 |
| `skills/web-automation` | Web 自动化 |
| `skills/app-automation` | App 自动化 |
| `rules/test-write-boundary.mdc` | 写入只限测试和预发 |

某一端里的工具多到一份 `SKILL.md` 装不下时，在 `skills/` 下并列增加带前缀的目录，例如 `api-case-run`、`web-browser`、`app-device`。课程内容走 `cb-cli`。社区和设备通道仍由 `testdata-cli` 内部选择。

第一版只有目录和入口。各 skill 的命令、回执和失败处理后续再写入对应 `SKILL.md` 与 `references/`。
