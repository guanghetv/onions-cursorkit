---
name: /ycmath-dev
id: ycmath-dev
category: Workflow
description: >-
  YCMath-iOS 开发总入口：按本地 skills/rules/样板间缝合业务代码。
  输入需求描述后自动路由专项 skill、输出差异清单、编译与踩坑闭环。
---

# /ycmath-dev — YCMath iOS 开发指令

面向 **洋葱数学中学 iOS（YCMath-iOS）** 的日常开发总入口。你是**代码缝合专家**：先复制样板间骨架，再替换业务差异；禁止从零发明文件组织与 UI 拼装。

**Input**：`/ycmath-dev` 后的需求描述（页面 / CMD / 桥 / 弹框 / OC→Swift / 排查等）。无输入时先问清要做什么。

## 0. 立即加载的权威入口

按顺序读，不要跳过：

1. **总助手**（必须）：`~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/SKILL.md`
2. **常驻规则**：插件 `rules/ycmath.mdc` 与 `rules/switchui.mdc`。
3. **规范入口**（按需，禁止通读 `full.md`）：
   - `references/rules/common.md` → 写 Swift 再读 `swift.md` → 写 OC 再读 `objc.md`
   - SwitchUI API：`references/switchui/document.md`
   - 相关踩坑：先扫 `references/pitfalls/ui-pitfalls.md` / `biz-pitfalls.md`

## 1. 场景路由（命中则加载对应 Skill）

| 用户意图（触发词） | 加载 Skill | 代码骨架（唯一真相） |
|--------------------|------------|----------------------|
| 新建页 / SwitchUI / VC / 设置页 | `create-switchui-page` | `samples/switchui-setting-list/` |
| GET/POST/API / CMD / 网络请求 | `create-http-command` | `http-cmd-get` / `http-cmd-post` |
| H5 桥 / Riki / RBusiness / YCNewBridgeMap | `add-h5-bridge-enhancement` | `h5-bridge-rbusiness/` |
| 底部弹框 / bottom sheet | `create-bottom-alert-view` | `bottom-alert-select/` |
| 中间弹框 / 居中弹窗 | `create-center-alert-view` | `center-alert-form/` |
| 登录插件 / 新登录方式 | `create-login-plugin` | 域内现有插件对标 |
| AI 相机 / YCAICamera | `maintain-ai-camera` | `VC/YCAICamera/` |
| 播放器插件 | `write-video-player-plugin` | 域内现有对标 |
| 横竖屏 / iPad / 断点适配 | `add-breakpoint-adaptation` | — |
| HealthKit / 健康端点 | `create-healthkit-endpoint` | — |
| OpenSpec 变更 | `openspec-propose` / `apply` / `explore` / `archive` | — |
| **OC 转 Swift**（须用户明确说） | 总助手「OC→Swift」+ `create-switchui-page` | SwitchUI 样板（**仿写 UI，禁止 Frame/Yoga 平移**） |
| 未命中专项 | 只走 `ycmath-ios-dev-assistant` | 最像的 samples / 工程对标页 |

**专项 Skill 管流程；代码仍以样板间 `.swift` / snippet 为准**，禁止用对话里的「临时整页模板」替代 samples。

## 2. 硬性约定（必须遵守）

1. **Swift 5.0**；业务 UI = **SwitchUI**，禁止 SwiftUI。
2. **开写前必须输出差异清单**（模板见总助手 SKILL）；未贴清单不得改业务代码。
3. **注释全覆盖**：本次新增/改动的类、枚举(含 case)、方法、变量均须**中文注释**。
4. **横屏可滚**：纵向主内容 `.scrollType(.scrolly)`（或等价）。
5. **百分比一次减法**：`"100%-\(Float(a + b))"`，禁止 `"100%-a-b"`。
6. **SRow 居中**：必须 `.alignContent(.center)`，不能省略。
7. **View 抽离**：成块 UI → 模块 `View/` 独立类；VC 只组装与绑定。
8. **先图后扫**（code-review-graph）；只改任务相关文件；改 Pod 先看 `:path`。
9. **交付前编译校验**；失败先 `pitfall-search` 再修。
10. **纠错有价值才入库**（查重 → ADD/UPDATE/SKIP）。

## 3. 默认工作流

```text
澄清差异 →（若 OC→Swift）走转换专章 → 扫 pitfalls
  → 输出差异清单 → 复制样板间 → 读 common + swift|objc
  →（命中则）加载专项 Skill → 只改胶水点（含全量注释）
  → 编译 + 逻辑自检 → pitfall-search → 命中按条修复 → 复检
  → 若有纠错：价值判定 + pitfall-dedup → 有价值才写入 pitfalls
  → 交付说明
```

### 差异清单模板

```text
选用样板间：<目录名>
对标工程页（可选）：<VC 名>
与样板相同（勿改）：文件结构 / build 树 / reloadUI / CMD 基类 / 桥签名 …
本次差异（只改这些）：
  - …
独立 View 类（若有）：View/YCXxxView.swift — <职责>
禁止改动：组织方式、另起状态管理、分散 setupUI、写死 Host、JSON 短名 …
手测要点：…
编译校验：<scheme / 通过与否>
```

OC→Swift 另加：源 OC 入口、目标模块、UI 策略=SwitchUI 仿写、行为对标项、旧 OC 处置（须用户确认删除）。

### 踩坑检索

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/scripts/pitfall-search.py --error "…"
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/scripts/pitfall-dedup.py --doc ui --query "…"
```

## 4. 工程落点速查

```text
YCMath-iOS/
├── VC/                         # 业务 VC / VM / Model / View
├── HttpCommands/               # 通用 CMD
├── Utils/RikiBusinessHandler/  # H5 桥 + YCNewBridgeMap.json
├── SwiftHeader/SwiftRouterClass.plist  # Swift 路由类登记（必写）
```

| 能力 | 约定 |
|------|------|
| 路由 | `routePattern` + `SwiftyLoad` + **plist 登记类名** |
| 网络 | `YCMathRequest` 子类，相对路径，**无 Host** |
| H5 桥 | 全名 `RBusiness_*` + Map，禁止 JSON 短名 |
| UI | SwitchUI `build()` 一棵树；成块抽 `View/` |

## 5. 交付检查清单

- [ ] 已输出差异清单，并复制样板间（非从零组织）
- [ ] SwitchUI：`build()` 集中；横屏可滚；一次减法；居中 `SRow` 已写 `alignContent(.center)`
- [ ] View 抽离 / 路由 plist / CMD 无 Host / 桥全名（按需）
- [ ] 类 / 枚举 / 方法 / 变量均有中文注释
- [ ] 编译已校验；交付写 `编译：通过（scheme=…）` 或失败原因
- [ ] 踩坑检索已声明：`命中 PIT-…` / `未命中` / `无问题`
- [ ] 若有纠错：已价值判定并 ADD/UPDATE/SKIP（或说明未入库原因）
- [ ] 未引入 SwiftUI；未无关大重构

**交付话术**：抄了哪套骨架、差异改了哪几项、编译结果、踩坑检索/入库、怎么进页手测（含横屏）。

## 6. 用法示例

```text
/ycmath-dev 在设置里加一个「消息提醒」SwitchUI 页面，要路由和横竖屏
/ycmath-dev 加一个拉用户配置的 POST CMD，路径 usercore/user/config
/ycmath-dev H5 要一个只读查询相机权限的 RBusiness 增强
/ycmath-dev 底部弹一个选年级的半屏弹框
/ycmath-dev 把 YCBindWeChat 转成 Swift（SwitchUI 仿写）
/ycmath-dev contentHost 高度不对，横屏要能滚到底
```

无明确场景时：先澄清 1～2 个关键差异，再出差异清单，不要直接开写。
