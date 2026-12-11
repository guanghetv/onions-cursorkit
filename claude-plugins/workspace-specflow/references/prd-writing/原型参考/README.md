# 原型交互技能参考库

这十组技能供 Agent 在制作或修改产品原型时选用。先了解目标用户怎样在现有产品里完成这件事，再看本次改动需要哪些设计能力。Agent 可以借一条具体做法、组合几个包，也可以直接复用已有组件。技能的选择和调用顺序由 Agent 自行判断，PM 体验并确认本期产品方案。[原型制作与交付](../../../skills/prd-deliver/SKILL.md#只做或改原型)

从工作台根目录运行 `python3 原型参考/技能包.py` 可离线列出阅读入口。追加包名只看所选包，例如 `python3 原型参考/技能包.py ui-skills emilkowalski/skills`。从返回的本地文件进入。使用上游的命令示例时，把示例安装路径换成这里的实际目录。

| 包名 | 可借鉴的内容 | 官方入口 |
| --- | --- | --- |
| `ui-ux-pro-max-skill` | 检索触控、键盘、焦点、错误反馈、布局和技术栈建议。自带可本地查询的数据表。 | [技能与查询脚本](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/9ef93c0d87e466c23a5352ca0bc59f10c5fcca9f/.claude/skills/ui-ux-pro-max) |
| `taste-skill` | 界面的视觉方向、组件样式和真实页面上的细节打磨。 | [Taste Skill](https://github.com/Leonxlnx/taste-skill/tree/952435f63acece7d2fcb4b4d3c1786c1c43603e0/skills/taste-skill) |
| `impeccable` | 检查视觉层级、可读性、设备适配和异常状态，按具体问题精修。 | [技能与分项参考](https://github.com/pbakaus/impeccable/tree/69b9fe284c5f6566bb6766bb6c87e6ee12ea0ce5/.agents/skills/impeccable) |
| `emilkowalski/skills` | 手势、可打断的过渡、高频操作反馈，以及何时简化动效。 | [Emil 的设计工程技能集](https://github.com/emilkowalski/skills/tree/f2a50de0df80919bea4a498af1c7d2b38bce5ebf/skills) |
| `hallmark` | 根据访问意图组织整页、安排信息顺序，统一页面的视觉语言。 | [Hallmark](https://github.com/Nutlope/hallmark/tree/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark) |
| `huashu-design` | 用样张、草图或可点页面探索不同方向，方便 PM 比较方案。 | [花叔的设计技能与样例](https://github.com/alchaincyf/huashu-design/tree/59065698ad63f87ea1532c126c87f488d4f93fd6) |
| `unslop` | 对已有画面逐处检查间距、层级和装饰，定位具体控件并修正。 | [Unslop](https://github.com/heydamir/unslop/tree/620163eedb3529d9cd23a3994ed8d287d06f760d/skills/unslop) |
| `ui-skills` | 按任务查目录。本地配有维护者的 `ui-skills-root`、`improve-ui`，以及目录收录的 `interaction-design`，可直接参考交互状态和反馈。 | [注册表](https://github.com/ibelick/ui-skills/tree/8ed9064d4616c296b144319be4500deb65333514) · [维护者技能](https://github.com/ibelick/skills/tree/d6b14c379c5b5450d2a2584e27ee722a799d30fb/skills) · [交互设计](https://github.com/wshobson/agents/tree/e66c24f24d475dff3d34cc3042038b4003ced44e/plugins/ui-design/skills/interaction-design) |
| `stitch-skills` | 从页面提炼设计系统、生成不同屏幕、从设计转成组件。调用 Stitch 云端设计功能需要可用的 Stitch MCP。 | [Google Stitch 插件与技能](https://github.com/google-labs-code/stitch-skills/tree/347cd50212b2a293fadb84f106f5f5b79fabf4d8/plugins) |
| `baoyu-design` | 上游现名 Open Artifact。可参考可编辑画布、页面、设计系统和动效的实现约定。使用交互编辑器时需要相应运行环境。 | [技能入口](https://github.com/JimLiu/open-artifact/tree/1b838aa9bf6cbb4e17bd0b696ba8b8657ad409a9/skills/open-artifact) · [各类画布与页面](https://github.com/JimLiu/open-artifact/tree/1b838aa9bf6cbb4e17bd0b696ba8b8657ad409a9/artifact-types) |

## 在新工作区恢复

首次克隆工作台或本地缺包时，由 Agent 运行 `python3 原型参考/技能包.py --install`，也可在末尾指定缺少的包名。脚本按[版本清单](sources.lock)从官方仓库取得文件，放入本项目的 `原型参考/上游/`。日常读取已安装的资料可离线进行。上游工具提到的在线生成、上传素材和编辑器服务，按本次任务实际要用的环境办理。
