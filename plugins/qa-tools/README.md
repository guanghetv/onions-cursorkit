# qa-tools

测试工具插件。接口自动化、Web 自动化、App 自动化、三端共用的命令行，以及 PRD 评审阶段的仓库解析，都放在本插件的 `skills/` 下。

`workspace-specflow` 继续负责测试 spec、XMind 和 Case Flow 上传。本插件负责调用测试工具。

| 目录 | 覆盖 |
| --- | --- |
| `skills/testdata-cli` | 共用：查询和构造测试数据 |
| `skills/cb-cli` | 课程内容：查询和构造 course-builder 数据 |
| `skills/api-automation` | 接口自动化 |
| `skills/web-automation` | Web 自动化 |
| `skills/app-automation` | App 自动化 |
| `skills/prd-code-impact` | PRD 评审：解析实现仓库 |
| `rules/test-write-boundary.mdc` | 写入只限测试和预发 |

某一端里的工具多到一份 `SKILL.md` 装不下时，在 `skills/` 下并列增加带前缀的目录，例如 `web-browser`、`app-device`。课程内容走 `cb-cli`。通用查数造数走 `testdata-cli`。Web 执行器的内容和账号按该技能直接用 `cb-cli`、`onion-cli`。

`cb-cli`、`testdata-cli`、`api-automation`、`web-automation`、`prd-code-impact` 已写入安装、使用约定和入口。`app-automation` 仍是目录。
