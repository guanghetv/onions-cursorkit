# references 目录说明

YCMath iOS 开发助手的内置资料，**按用途分目录**，不走 MCP。

```text
references/
├── README.md
├── docs/                     # 对外说明
├── rules/                    # 开发规范（装修手册）
├── switchui/                 # SwitchUI API 文档
├── pitfalls/                 # UI / 业务踩坑库（写后检索修复 + 纠错入库）
│   ├── README.md             # 写后检索修复 + 价值判定入库
│   ├── ui-pitfalls.md
│   ├── biz-pitfalls.md
│   └── TEMPLATE.md
└── samples/                  # 代码模式 / 样板间（可复制骨架）
    ├── README.md
    ├── switchui-setting-list/
    ├── http-cmd-get/
    ├── http-cmd-post/
    ├── h5-bridge-rbusiness/
    ├── bottom-alert-select/
    ├── center-alert-form/
    └── ui-swift-best-practice.md
```

## 怎么读

| 场景 | 路径 |
|------|------|
| 每次开发前 | 输出差异清单 + `rules/common.md`；相关坑扫 `pitfalls/` |
| OC→Swift 转换 | 见助手 SKILL「OC→Swift 模块转换」；UI 复制 `switchui-setting-list` 仿写 |
| 新建 UI 页 | **复制** `samples/switchui-setting-list/` |
| GET / POST 接口 | **复制** `samples/http-cmd-get/` 或 `http-cmd-post/` |
| H5 增强 | **复制** `samples/h5-bridge-rbusiness/` 片段进现有 RBusiness |
| 底部 / 中间弹框 | **复制** `bottom-alert-select` / `center-alert-form` |
| 写 Swift / OC 规矩 | `rules/swift.md` / `objc.md` |
| SwitchUI API | `switchui/document.md` |
| AI 纠错沉淀 | `pitfalls/ui-pitfalls.md` / `biz-pitfalls.md`（流程见该目录 README） |
| 写后按错修复 | `scripts/pitfall-search.py --error "…"`（命中则按正确写法修） |
| 入库查重 | `scripts/pitfall-dedup.py` |
| 冷门 API | `rules/full.md`（**禁止通读**，按节跳读） |
| 团队介绍 / Onboarding | `docs/skill-intro-and-usage.md`（飞书副本见文内链接） |

**规范告诉「该怎样」；样板间展示「长什么样」；踩坑库告诉「别再这样错」。** Agent 应缝合样板，而不是从零编写组织方式。

细节见 [rules/INDEX.md](rules/INDEX.md)、[samples/README.md](samples/README.md)、[pitfalls/README.md](pitfalls/README.md)。

## 更新来源

| 本地文件 | 来源 |
|----------|------|
| `rules/full.md` | `YCOnion-MCP/project_rules.md` |
| `switchui/document.md` | `SwitchUI-MCP/SwitchUI-Utage.md` |
