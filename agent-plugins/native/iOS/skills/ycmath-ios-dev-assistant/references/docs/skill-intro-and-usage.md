# iOS YCMath 辅助开发助手（Skill）介绍与使用指南

> 插件路径：`~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/`
> 适用工程：洋葱数学中学 iOS 主工程 **YCMath-iOS**  
> 文档目标：说明 Skill 是什么、资料怎么组织、日常怎么用、以及对话样例。  
> 飞书同步稿：以本文件为准；更新后用 `lark-cli docs +update --command overwrite` 覆盖目标 Doc。

---

## 一、这是什么

**iOS YCMath 辅助开发助手**（`ycmath-ios-dev-assistant`）是 Cursor 里的**项目级 Skill**，作为 YCMath-iOS 日常开发总入口。

定位：**代码缝合专家**，不是从零发明组织方式的通用 iOS 生成器。

- 先找最像的**样板间骨架**（真实 `.swift` / snippet），再替换业务差异  
- 开写前强制输出**差异清单**  
- 规范内置在 `references/`（**不再依赖 MCP** 临时拉规范）  
- 专项 Skill（建页、CMD、H5 桥等）管**流程**；**代码仍以样板间为准**  
- 交付前强制**编译校验**与**踩坑检索**；纠错可沉淀进踩坑库  

一句话：**按洋葱数学 iOS 约定缝合代码，而不是按通用模板乱写。**

---

## 二、解决什么问题

| 痛点 | 助手怎么做 |
|------|------------|
| 规范靠 MCP，网络/授权不稳 | 规范内置 `references/`，本地直读 |
| 每次从零发明文件结构 / UI 拼装 | **样板间**：复制骨架只改胶水点 |
| Agent 把整页实现塞进对话当「临时样板」 | 强制**差异清单**，禁止通读 `full.md` |
| Swift / OC 示例混读易抄错 | 规范拆成 common + swift + objc |
| SwitchUI 结构散、像手搓 UIKit | 「UI 写到一块」（对齐鸿蒙 ArkTS） |
| 横屏裁切 / 高度算错反复踩 | UI 注意点 + 踩坑库检索修复 |
| AI 写错改对后经验丢失 | 踩坑库钩子：价值判定 + 查重后入库 |
| 用户要 OC 转 Swift 却平移 Frame | OC→Swift 专章：UI 必须 SwitchUI 仿写 |
| 专项 skill 内嵌大模板与样板漂移 | 专项 skill **流程 only**，码出样板间 |

---

## 三、目录结构

```text
~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/
├── SKILL.md                      # Agent 入口（硬性约定 / 差异清单 / 踩坑 / OC→Swift）
├── scripts/
│   ├── pitfall-search.py         # 写后按错误检索踩坑 → 正确写法
│   └── pitfall-dedup.py          # 入库查重 ADD/UPDATE/SKIP
└── references/
    ├── README.md
    ├── rules/                    # 项目开发规范
    │   ├── INDEX.md
    │   ├── common.md             # 必读
    │   ├── swift.md / objc.md
    │   └── full.md               # 冷门按节跳读，禁止默认通读
    ├── switchui/document.md
    ├── pitfalls/                 # ★ 踩坑库
    │   ├── README.md             # 价值判定、写后检索、入库流程
    │   ├── ui-pitfalls.md
    │   ├── biz-pitfalls.md
    │   └── TEMPLATE.md
    ├── samples/                  # ★ 代码模式（样板间）
    │   ├── README.md
    │   ├── switchui-setting-list/
    │   ├── http-cmd-get / http-cmd-post/
    │   ├── h5-bridge-rbusiness/
    │   ├── bottom-alert-select /
    │   ├── center-alert-form/
    │   └── ui-swift-best-practice.md
    └── docs/
        └── skill-intro-and-usage.md  # 本文
```

工程级 Hook（与 Skill 配套）：

- 插件 `hooks/hooks.json`：`sessionStart` 注入踩坑提醒；`stop` 收尾检查是否检索/入库

仓库规则同步：

- 插件 `rules/ycmath.mdc` → 上述规范路径
- 插件 `rules/switchui.mdc` → SwitchUI +「UI 写到一块」

---

## 四、硬性约定（必知）

1. **Swift 5.0**；业务页用 **SwitchUI**，禁止 SwiftUI。UI 写到一块（`build()` 树）。  
2. **代码模式优先**：先复制 `samples/<骨架>/` 真实文件，再读规矩。  
3. **开写前必须输出差异清单**（见第五节）；未贴清单不得改业务代码。  
4. **禁止通读** `rules/full.md`；禁止再调 MCP 拉规范。  
5. **注释全覆盖**：本次新增/改动的类、枚举（含 case）、方法、变量均须**中文注释**。  
6. **交付前必须编译校验**：有报错先修再交付；失败时先跑踩坑检索再盲改。  
7. **横屏内容可滚动**：纵向平铺主内容须 `.scrollType(.scrolly)`（或等价）。  
8. **SwitchUI 百分比只支持一次减法**：`"100%-N"`；多块固定区先相加，如 `"100%-\(Float(navH + bottomH))"`，禁止 `"100%-a-b"`。  
9. **SRow 默认居左**：设计稿居中时必须 `.alignContent(.center)`，不能省略。  
10. **VC 内 View 抽离**：成块 UI 落到模块 `View/` 独立类；VC 以组装与绑定为主，勿堆整页叶子树。  
11. **踩坑库钩子**：写后编译/逻辑自检发现问题 → `pitfall-search` 按命中条修复；纠错后价值判定 + 查重，有价值才入库。  
12. **OC→Swift（仅用户明确要求）**：UI 必须用 SwitchUI **重新仿写**，禁止 Frame/Yoga 逐行翻译。  

### UI 写到一块（对齐 ArkTS）

- 视觉结构只在 `build()` 及由其调用的 `*Component()`  
- 成块 UI 优先独立 View 类（模块 `View/`），VC 只组装；每个 View 内部仍集中 `build()`  
- 禁止多个生命周期 / `setupXxx` 里分散 `addSubview`  
- `bindData` / `bindAction` 只做绑定；`reloadUI` 改锚点或整树重建  
- 底栏可 `position` 钉底；其上表单/列表仍须可滚，并留底栏高度空白  

---

## 五、差异清单（强制模板）

```text
选用样板间：<目录名，如 switchui-setting-list>
对标工程页（可选）：<如 YCPrivateAndSecurityVC>
与样板相同（勿改）：文件结构 / build 树 / reloadUI / CMD 基类 / 桥签名 …
本次差异（只改这些）：
  - …
独立 View 类（若有）：View/YCXxx…View.swift — <职责>
禁止改动：组织方式、另起状态管理、分散 setupUI、写死 Host、JSON 短名 RSystem …
手测要点：…
编译校验：<scheme / 命令 / 通过与否>
```

**若为 OC→Swift 转换**，须额外包含：

```text
转换类型：OC→Swift 模块
源 OC 入口：<如 YCBindWeChatVC.m / 目录>
目标 Swift 模块：<YCMath-iOS/VC/…>
UI 策略：SwitchUI 仿写（非 Frame/Yoga 逐行翻译）
选用样板间：switchui-setting-list（+ 弹框样板若有）
行为对标（须保留）：路由 / 入参 / 接口 / 校验 / 埋点 / 跳转 …
明确不迁（若有）：共享 OC CMD、第三方桥 …
旧 OC 处置：保留并存 | 删文件 | 仅改入口（须用户确认）
```

---

## 六、踩坑库系统（写后检索 + 纠错入库）

### 写后自动检索与修复

缝合完成、编译/逻辑自检发现问题后，**先检索踩坑再改代码**：

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/scripts/pitfall-search.py \
  --error "编译错误或逻辑疑点"
```

| 输出 | 动作 |
|------|------|
| `APPLY_PITFALL` | 按最高分条目的 `fix_hint`（正确写法）修改并复检 |
| `NO_MATCH` | 常规修复；修通后评估是否入库 |

交付须写：`踩坑检索：命中 PIT-… / 未命中 / 无问题`。

### 纠错后入库

出现「AI 写错 → 已改对」且经验可复用时：

1. **价值判定**（笔误、无关环境依赖如 ALXPrinter、与旧条完全重复 → 不入库）  
2. 分类：UI → `ui-pitfalls.md`；业务 → `biz-pitfalls.md`  
3. 查重：`pitfall-dedup.py` → ADD / UPDATE / SKIP  
4. 高频结论可升格进 `SKILL.md` 硬性约定  

### 已有代表性条目

- **PIT-UI-001**：百分比尺寸只支持一次减法  
- **PIT-UI-002**：勿对 `UIImageView`/`UILabel` 调 `alignSelf`，用 `SRow` + `alignContent(.center)`  
- **PIT-UI-003**：`SRow` 默认居左，居中 UI 必须写 `.alignContent(.center)`  

细则见 `references/pitfalls/README.md`。

---

## 七、OC→Swift 模块转换

默认**不主动**把大块 OC 翻成 Swift。仅当用户明确要求时：

| 原则 | 说明 |
|------|------|
| 业务对齐、UI 重做 | OC 是行为规格；界面用 SwitchUI 按视觉与交互仿写 |
| 骨架来自样板 | `switchui-setting-list` / 弹框样板 |
| 禁止混搭 / 假迁移 | 同一页禁止半截 Frame + 半截 SwitchUI；禁止 Swift 里平移 Masonry/Yoga |
| 能复用则复用 | 共用 CMD/Model 可暂留 OC；页面 UI 必须 Swift + SwitchUI |
| 入口可切换 | 路由 / Demo / push 指向新 VC；删旧 OC 须用户确认 |

行为对标手测：原入口能进新页、主路径一致、横屏可滚、弹框不错位、调用方未断。

---

## 八、怎么读规范与样板

| 场景 | 读什么 |
|------|--------|
| 每次开发前 | 差异清单 → `samples/` 骨架 → `rules/common.md`；相关坑扫 `pitfalls/` |
| 写 Swift | `rules/swift.md` |
| 写 OC / RBusiness | `rules/objc.md` |
| 新建 SwitchUI 页 | **复制** `samples/switchui-setting-list/` |
| GET/POST CMD | **复制** `http-cmd-get` / `http-cmd-post` |
| H5 桥增强 | **复制** `h5-bridge-rbusiness/` |
| 底部 / 中间弹框 | **复制** `bottom-alert-select` / `center-alert-form` |
| OC→Swift | SKILL「OC→Swift」+ SwitchUI 样板 |
| SwitchUI API | `switchui/document.md` |
| 冷门 API | `rules/full.md` **按节跳读** |

推荐顺序：

```text
（若 OC→Swift）转换专章 → 扫 pitfalls → 差异清单 → samples/<骨架>
  → rules/common + swift|objc → 编译 + pitfall-search → 入库评估 → 交付
```

---

## 九、默认工作流

```text
澄清差异 →（若 OC→Swift）走转换专章 → 扫 pitfalls → 输出差异清单
  → 复制样板间 → 读 common + 语言分册
  →（命中则）专项 Skill → 只改胶水点（含全量注释）
  → 编译+逻辑自检 → pitfall-search → 命中则按条修复 → 复检
  → 若有纠错：价值判定+查重+有价值才写入 pitfalls
  → 交付说明
```

### 专项 Skill 路由

| 场景 | Skill | 骨架仍用 |
|------|--------|----------|
| 新建 SwitchUI 页 | `create-switchui-page`（流程 only） | `switchui-setting-list` |
| OC→Swift 转换 | 本助手「OC→Swift」+ `create-switchui-page` | `switchui-setting-list`（+ 弹框样板） |
| 网络 CMD | `create-http-command`（流程 only） | `http-cmd-get` / `http-cmd-post` |
| H5 / Riki 增强 | `add-h5-bridge-enhancement` | `h5-bridge-rbusiness` |
| 登录插件 | `create-login-plugin` | 域内现有插件对标 |
| AI 相机 | `maintain-ai-camera` | 域内 fork |
| 播放器插件 | `write-video-player-plugin` | — |
| 横竖屏断点 | `add-breakpoint-adaptation` | — |
| 底部 / 中间弹框 | `create-bottom-alert-view` / `create-center-alert-view` | `bottom-alert-select` / `center-alert-form` |
| iOS 发版 GitFlow | `ycmath-ios-release-gitflow` | — |

---

## 十、使用方法样例

在 Cursor Agent 对话里可以说（也可先 `@ycmath-ios-dev-assistant`）：

### 样例 1：新建设置页

> 按 YCMath 助手，在设置里加一个「消息提醒」SwitchUI 页面，要路由和横竖屏。

期望：差异清单 → 复制样板 → `build()` 一棵树 → 登记 `SwiftRouterClass.plist` → 编译 + 踩坑检索说明。

### 样例 2：加网络接口

> 加一个拉用户配置的 CMD，POST，路径 usercore/user/config。

期望：复制 `http-cmd-post`；**不写死 Host**。

### 样例 3：H5 调原生

> H5 要一个只读查询相机权限的增强，挂到 RBusiness。

期望：复制 `h5-bridge-rbusiness`；JSON value 用全名 `RBusiness_*`。

### 样例 4：OC 转 Swift

> 把 YCBindWeChat 这个绑定微信模块转成 Swift 来实现。

期望：输出 OC→Swift 差异清单 → SwitchUI 仿写 UI → CMD 可暂留 OC → 改入口 → 行为对标手测。

### 样例 5：纠偏高度 / 横屏

> contentHost 高度不对；横屏要能滚到底。

期望：按 PIT-UI-001 / 硬性约定改成一次减法 + `.scrollType(.scrolly)`。

### 样例 6：只问方案

> 这个模块用 Swift 新开页还是改现有 OC？

期望：新建倾向 Swift + SwitchUI；未明确要求时不主动整体翻 OC。

---

## 十一、工程落点速查

```text
YCMath-iOS/
├── VC/                         # 业务（VC / VM / Model / View / CMD）
├── HttpCommands/               # 通用网络 CMD
├── Utils/RikiBusinessHandler/  # H5 桥 + YCNewBridgeMap.json
├── SwiftHeader/SwiftRouterClass.plist  # Swift 路由类登记
├── Managers/
├── AppDelegate/
└── infoPlist/
```

| 能力 | 入口 |
|------|------|
| 原生路由 | `routePattern` / `SwiftyLoad` / `ycmath://` + **plist 登记** |
| H5 → 原生 | `YCNewBridgeMap.json` + `RBusiness_*` |
| 网络 | `YCMathRequest` 子类（相对路径，无 Host） |
| 声明式页 | SwitchUI + `samples/switchui-setting-list` |
| 踩坑 | `references/pitfalls/` + `scripts/pitfall-*.py` |

---

## 十二、交付前自检

- [ ] 已输出差异清单，并复制样板间（非从零组织）  
- [ ] SwitchUI：`build()` 集中；横屏可滚；`"100%-N"` 只减一次；居中 `SRow` 已写 `.alignContent(.center)`  
- [ ] **View 抽离**：成块 UI 已落到 `View/`；VC 以组装为主  
- [ ] Swift 路由页：已写入 `SwiftRouterClass.plist`（需要时）  
- [ ] CMD：无 Host；桥：全名 `RBusiness_*` + Map  
- [ ] 注释：类 / 枚举(case) / 方法 / 变量均已中文注释  
- [ ] 编译已校验；失败时已 `pitfall-search` 并按命中修复（或说明无关环境错误）  
- [ ] 踩坑检索结果已写明；若有纠错则已价值判定并 ADD/UPDATE/SKIP  
- [ ] OC→Swift：UI 为仿写非平移；行为对标手测已列  
- [ ] 交付含：改了什么 / 没改什么 / 编译 / 踩坑 / 怎么进页手测  
- [ ] 未引入 SwiftUI；未无关大重构  

---

## 十三、规范与样板如何更新

| 本地文件 | 说明 |
|----------|------|
| `rules/full.md` | 来自 `YCOnion-MCP/project_rules.md` 快照；更新后同步分册 |
| `switchui/document.md` | 来自 `SwitchUI-MCP/SwitchUI-Utage.md` |
| `samples/*` | **代码唯一真相**；专项 skill 内禁止再塞一整套可漂移模板 |
| `pitfalls/*` | AI 纠错沉淀；有价值才 ADD/UPDATE |
| 本文 / 飞书 Doc | 改本地本文后 `overwrite` 覆盖飞书 |

---

## 十四、相关链接（仓库内）

- Skill 主文件：`~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/SKILL.md`
- 样板索引：`references/samples/README.md`  
- 规范索引：`references/rules/INDEX.md`  
- 踩坑库：`references/pitfalls/README.md`  
- 本文：`references/docs/skill-intro-and-usage.md`

飞书文档（团队分享）：https://guanghe.feishu.cn/docx/TBeTd2yBpowG26xQuwwcdJOPnwe

---

*以仓库最新文件为准；飞书稿为同步副本。*
