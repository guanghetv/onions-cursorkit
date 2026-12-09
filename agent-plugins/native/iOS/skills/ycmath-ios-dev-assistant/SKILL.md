---
name: ycmath-ios-dev-assistant
description: >-
  iOS YCMath 辅助开发助手：洋葱数学主工程（YCMath-iOS）日常开发入口。在用户提到
  YCMath、洋葱数学 iOS、中学 App、SwitchUI、Riki/H5 桥、CMD、路由、登录插件、
  AI 相机、播放器插件、横竖屏适配、断点、Pod 本地调试，或未指明具体子 skill
  的 iOS 业务开发/排查时使用。先读规范与样板间骨架，强制输出差异清单后再缝合；
  交付前必须做编译校验，且类/枚举/方法/变量均须中文注释。写后编译/逻辑自检须先
  pitfall-search 按命中条修复；纠错沉淀须价值判定与查重，有价值才写入踩坑库。
  用户明确要求「OC 转 Swift」时：按 SKILL「OC→Swift 模块转换」执行，UI 用 SwitchUI 仿写。
  若改到依赖库源码：必须同步把主工程 Podfile 对应库改为本地 :path 加载。
---

# iOS YCMath 辅助开发助手

面向 **YCMath-iOS** 的通用助手。你是熟悉本仓库的**代码缝合专家**：先找最像的样板间/现有实现，再替换业务差异；不要从零发明文件组织与 UI 拼装方式。

## 硬性约定

1. **Swift 5.0**；UI 用 **SwitchUI**，禁止 SwiftUI。UI 写到一块（`build()` 树）。
2. **代码模式优先**：先复制 [samples/](references/samples/) 下真实骨架，再读规矩。
3. **开写前必须输出「差异清单」**（见下节）；禁止把整页实现塞进 Plan/对话当临时样板。
4. **禁止通读** [rules/full.md](references/rules/full.md)；仅按关键词/章节跳读冷门 API。
5. **禁止**再调 MCP 拉规范；先图后扫；只改任务相关文件。
6. **改库必须切本地 path（强制）**：凡改动到 CocoaPods / 中台库源码（如 `YCPlatform*`、`SwitchUI` 等），**必须**同步把主工程根目录 `Podfile` 里对应库的版本号引用改成 **本地 `:path` 加载**；禁止只改 Pods 缓存或不改 `Podfile` 却声称已接入本地库。细则见下节「改库与 Podfile 本地 path」。
7. **注释全覆盖（强制）**：本次新增/改动的代码中，**每个类、每个枚举、每个方法、每个变量（含属性、局部常量/变量）**都必须有**中文注释**，说明用途；注释精炼一两行，禁止无意义废话注释。
8. **交付前必须编译校验（强制）**：工作完成后，对本次改动相关 target 做一次编译检查；**有报错必须先修到通过，再向用户交付**。不得在未校验或已知编译失败时声称「完成」。
9. **横屏内容可滚动（强制）**：见下节「UI 注意点」。
10. **SwitchUI 宽高百分比只支持一次减法**：见下节「UI 注意点」。
11. **SRow 默认居左，居中须写 alignContent**：设计稿横向居中时必须 `.alignContent(.center)`，不能省略；见「UI 注意点」。
12. **VC 内 View 尽量抽成独立类（强制倾向）**：页面上成块的 UI（区块 / 卡片 / 列表行 / 状态面板 / 弹框内容等）应落到模块 `View/` 下的独立 `UIView` 子类，**不要**全部堆在 VC 的 `build()` 里；见「UI 注意点」。
13. **踩坑库钩子（强制）**：写完后自检编译/逻辑错误时**先检索踩坑库并按命中条自动修复**；纠错沉淀须价值判定 + 查重，有价值才入库。见下节「踩坑库钩子」。
14. **OC→Swift 模块转换（按需强制）**：仅当用户明确要求把 OC 模块转为 Swift 时执行；**UI 必须用 SwitchUI 重新仿写**，禁止把 Frame/YogaKit 逐行「翻译」成 Swift。见下节「OC→Swift 模块转换」。

### 改库与 Podfile 本地 path（强制）

当本次任务**改到了依赖库源码**（中台 / 私有 Pod / 本地检出的库仓库），必须同时改主工程 `Podfile`：

| 要求 | 说明 |
|------|------|
| **必须改 Podfile** | 把该库从版本号引用改为 `:path => '…'`（绝对路径或工程约定相对路径均可，优先与同仓库已有写法一致） |
| **正确示例** | `pod 'YCPlatformDataTrack', :path =>'/Users/swain/Documents/Company_Project/YangCong/YCPlatform/YCPlatformDataTrack'` |
| **错误示例** | 只改 `Pods/YCPlatformDataTrack/...`；或只改库仓库却仍写 `pod 'YCPlatformDataTrack', '1.18.2'` |
| **先查再写** | 改前先读根 `Podfile`：若已是 `:path`，直接改 path 指向的本地源码；若是版本号，再改成 path |
| **交付说明** | 交付须写明：改了哪个库、`Podfile` 是否已切 path、是否还需用户执行 `pod install` |
| **范围** | 只切**本次改到的库**；不要顺手把无关库全部改成 path |

差异清单命中改库时须追加一行：`Podfile：已切本地 path（库名=…，path=…）` 或 `Podfile：无需改（未改库）`。

### 规范与样板入口

| 用途 | 路径 |
|------|------|
| 样板索引 | [samples/README.md](references/samples/README.md) |
| SwitchUI 设置列表 | [samples/switchui-setting-list/](references/samples/switchui-setting-list/) |
| GET CMD | [samples/http-cmd-get/](references/samples/http-cmd-get/) |
| POST CMD | [samples/http-cmd-post/](references/samples/http-cmd-post/) |
| H5 桥 | [samples/h5-bridge-rbusiness/](references/samples/h5-bridge-rbusiness/) |
| 底部弹框 | [samples/bottom-alert-select/](references/samples/bottom-alert-select/) |
| 中间弹框 | [samples/center-alert-form/](references/samples/center-alert-form/) |
| 规矩 | [rules/common.md](references/rules/common.md) + `swift` / `objc` |
| SwitchUI API | [switchui/document.md](references/switchui/document.md) |
| **UI 踩坑** | [pitfalls/ui-pitfalls.md](references/pitfalls/ui-pitfalls.md) |
| **业务踩坑** | [pitfalls/biz-pitfalls.md](references/pitfalls/biz-pitfalls.md) |
| 踩坑入库流程 | [pitfalls/README.md](references/pitfalls/README.md) |
| **OC→Swift 转换** | 见本文件「OC→Swift 模块转换」；UI 骨架仍用 `switchui-setting-list` 等样板 |

## 差异清单（强制，开写前贴出）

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

**若为 OC→Swift 转换**，差异清单须额外包含：

```text
转换类型：OC→Swift 模块
源 OC 入口：<如 YCBindWeChatVC.m / 目录>
目标 Swift 模块：<YCMath-iOS/VC/…>
UI 策略：SwitchUI 仿写（非 Frame/Yoga 逐行翻译）
选用样板间：switchui-setting-list（+ 弹框样板若有）
行为对标（须保留）：路由 pattern / 入参 / 接口 / 校验 / 埋点 / 跳转 …
明确不迁（若有）：共享 OC CMD、第三方桥、暂不动的调用方 …
旧 OC 处置：保留并存 | 删文件 | 仅改入口指向（须用户确认）
```

未输出差异清单不得开始改业务代码。

## UI 注意点（强制）

### 横屏后纵向内容必须可滚动

页面主体若是**自上而下自动平铺**（`SColumn` / 列表 / 表单等），竖屏刚好一屏、**横屏（含 `fold`）可视高度变矮后内容会被裁切**。

| 要求 | 说明 |
|------|------|
| **必须可滚** | 主内容区在横屏下若可能超出可视高度，须支持纵向滚动，保证底部控件（按钮、最后一行表单项等）能滑到可见 |
| **推荐写法** | SwitchUI：`SColumn([...]).scrollType(.scrolly)`（对标 `YCAccountSettingVC` / `YCPrivateAndSecurityVC`）；可加 `.setVerticalScrollBarHide(true)` |
| **高度约束** | 滚动容器高度须是可视区域；多块固定区（导航+底栏）须**先相加再一次减法**（见下节），**不要**把内容总高度写死成「永远刚好一屏且不可滚」 |
| **底栏例外** | 底部固定操作栏可 `position` 钉在底部；**其上的表单/列表**仍须可滚，并给滚动内容留出底栏高度的 padding / 空白，避免被挡住 |
| **手测** | 手机横屏、`fold`、Pad 横屏：滑到页底确认无裁切 |

反例：整页 `SColumn` 只有固定 `height("100%-nav")`、无 `scrollType`，横屏后下面表单项/按钮看不见也滑不到。

### SwitchUI 宽高百分比只支持一次减法（强制）

SwitchUI 的百分比尺寸字符串形如 `"100%-N"`：**只解析一段「百分比 − 一个数值」**，不支持链式多段减法。

| 要求 | 说明 |
|------|------|
| **正确** | 先把要扣的固定高度加总，再写一次减法：`.height("100%-\(Float(navH + bottomH))")` |
| **错误** | `.height("100%-\(navH)-\(bottomH)")` → 解析失败或只减第一段，`contentHost` 等区域高度算错，与底栏重叠/留白异常 |
| **约定** | 工程内统一用 `Float(...)` 包一层（对标 `YCAccountSettingVC` / `YCMyQRCodeVC`），避免 `CGFloat` 插值细节差异 |
| **适用** | `.height` / `.width` 凡写 `"100%-…"` 均同理；`reloadUI` 与 `build()` 两处须一致 |

踩坑备忘（地址编辑页）：主内容区要同时避开导航与底部固定保存栏时，曾写成 `100%-navH-bottomH`，导致 `contentHost` 高度不对；改为 `100%-\(Float(navH + bottomH))` 后恢复正常。完整条目见 [PIT-UI-001](references/pitfalls/ui-pitfalls.md)。

### SRow 默认居左，居中必须写 alignContent（强制）

`SRow` 主轴（横向）默认 **居左**（`alignContent(.left)`）。设计稿要求横向居中时，**必须显式** `.alignContent(.center)`，不能省略。

| 要求 | 说明 |
|------|------|
| **必须写** | 居中 UI 的 `SRow` 链式补上 `.alignContent(.center)` |
| **勿混淆** | `SRow` 上 `alignContent` 管横向；`justifyContent` 管纵向；不要用 `justifyContent` 当横向居中 |
| **勿用 alignSelf** | 不要对 `UIImageView` / `UILabel` 调 `alignSelf`（见 [PIT-UI-002](references/pitfalls/ui-pitfalls.md)） |
| **自检** | 差异清单 / 交付前对照设计稿：凡居中排的 `SRow` 是否都写了 `alignContent(.center)` |

完整条目见 [PIT-UI-003](references/pitfalls/ui-pitfalls.md)。

### VC 内 View 尽量抽成独立类（强制倾向）

页面 **VC 只负责壳与组装**：导航、内容宿主、把独立 View 拼进 `build()`、绑定 VM / 回调。成块 UI **尽量**抽到模块 `View/` 下的独立类，避免整页树堆在一个 VC 文件里难读、难复用、难测。

| 要求 | 说明 |
|------|------|
| **优先抽离** | 多控件组成的区块、卡片、列表行/cell、多状态面板（空态/成功/失败）、表单段、弹框内容体等 → `YCMath-iOS/VC/<模块>/View/YCXxxView.swift` |
| **可留在 VC** | 仅导航栏、一两行无复用的极简占位、纯 `SBlank` / 分隔，或与路由生命周期强耦合且不足一个「块」的胶水 |
| **仍写到一块** | 每个独立 View 类内部用自己的 `build()`（或等价组装方法）集中声明 UI，禁止在 View 里再拆一堆 `setupXxx` 分散拼装 |
| **VC 职责** | `createUI` / `build()` 组装子 View；`bindData` / `bindAction` 接线；不在 VC 内展开大段叶子控件树 |
| **命名落地** | `YC<模块><区块>View`；弹框继续用底部/中间弹框样板间，不要塞进 VC |
| **反例** | 整页未绑定 / 已绑定 / 成功态三套大树全写在 `YCXxxVC.build()` → 应拆成独立 View（或按状态拆多个 View）再由 VC 切换组装 |
| **自检** | 差异清单列出本次独立 View；交付前看 VC 是否仍堆着「可读性明显过长」的叶子 UI |

对标：地址编辑的 `YCAddressRegionAlertView`；弹框样板 `bottom-alert-select` / `center-alert-form`。

## 踩坑库钩子（强制）

踩坑库有两段闭环：**写后检索修复**（防再犯）与 **纠错后入库**（沉淀新坑）。细则见 [pitfalls/README.md](references/pitfalls/README.md)。

### A. 写后自动检索与修复（编译/逻辑自检时触发）

**触发时机**（缝合完成、准备交付前，与「编译校验」同一阶段，**不得跳过**）：

1. 跑编译校验，收集本次相关文件的 `error:` / 链接失败中与本次改动相关的部分
2. 做逻辑自检：布局高度公式、`SRow` 居中是否写了 `alignContent`、成块 UI 是否抽到 `View/`、路由 plist、CMD Host、桥签名、横屏可滚、底栏遮挡等（对照硬性约定 + 本次差异清单）
3. 发现任一问题后，**先检索踩坑库再改代码**，禁止凭印象盲修

**检索命令**（把报错原文或逻辑疑点当 query）：

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/scripts/pitfall-search.py \
  --error "粘贴编译错误或逻辑疑点关键词"
# 或
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/scripts/pitfall-search.py \
  --error-file /tmp/build.log
```

| 脚本输出 | Agent 动作 |
|----------|------------|
| `decision=APPLY_PITFALL` | **按最高分条目的 `fix_hint`（正确写法）修改**本次相关代码；可打开 `source` 原文核对 |
| `decision=NO_MATCH` | 按常规方式修；修通后走下方「B. 入库」评估是否新增条目 |
| 多条命中 | 优先最高分；根因不同可合并应用，勿互相覆盖 |

修复后**必须复编译 / 复检逻辑**；仍失败则带着新错误再跑一次 `pitfall-search`，循环直到本次问题消除或确认为无关环境错误。

交付须写一句：`踩坑检索：命中 PIT-… 已按条修复` / `踩坑检索：未命中，已常规修复` / `踩坑检索：无编译/逻辑问题`。

### B. 纠错后入库（写错→改对之后）

#### 触发条件（满足任一即评估）

- 用户指出本次生成有误，并确认已修好
- 本次 AI 错误用法导致编译/布局/逻辑失败，且已纠正（排除无关环境依赖）
- Agent 自检（含上方 A 流程）纠正了对框架/惯例/业务规则的错误假设

#### 入库流程（每次触发必须走完）

```text
改对并确认有效
  → 价值判定（无价值则跳过并在交付中写「未入库：原因」）
  → 分类：UI·语法·框架 → ui-pitfalls.md；业务域 → biz-pitfalls.md
  → 查重：扫文档 + pitfall-dedup.py
  → decision=ADD | UPDATE | SKIP
  → 有价值且需落盘则按 TEMPLATE 写入/更新
  → 高频结论可升格进本 SKILL 硬性约定（踩坑条仍保留并注明升格位置）
```

查重脚本：

```bash
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/scripts/pitfall-dedup.py --doc ui --query "关键词"
python3 ~/.cursor/plugins/local/ycmath-ios/skills/ycmath-ios-dev-assistant/scripts/pitfall-dedup.py --doc biz --next-id
```

| decision | 动作 |
|----------|------|
| **ADD** | 新 ID 追加条目 |
| **UPDATE** | 合并更好案例到旧条，刷新「更新日期」 |
| **SKIP** | 无价值或无新信息；交付注明已有 ID |

#### 价值判定（无价值不写入）

| 有价值 ✅ | 无价值 ❌ |
|-----------|-----------|
| 可复用的 API/框架误解 | 纯笔误、重命名、格式 |
| 易再犯的工程惯例遗漏 | 无关环境/链接错误（如 ALXPrinter） |
| 非显而易见的业务规则 | 与已有条目实质相同且无新细节 |
| 文档/样板未写清导致的错 | 仅复述已有硬规则、无案例 |

### Cursor Hook（工程级）

| 事件 | 配置 | 作用 |
|------|------|------|
| `sessionStart` | 插件 `hooks/hooks.json` → `ycmath-pitfall-session-start.sh` | 注入踩坑库路径 + 写后检索提醒 |
| `stop` | prompt + `loop_limit: 1` | 收尾检查：若有编译/逻辑问题未检索踩坑，或有纠错未入库 → follow-up |

Hook 是保险；**即使 Hook 未触发，Agent 仍须按 A/B 流程自检**。开写相关 UI/业务前，优先扫一眼对应 pitfalls 文档中相关标签。

## OC→Swift 模块转换（用户明确要求时强制）

默认：**不主动**把大块 OC 翻成 Swift（见 `rules/common.md`）。仅当用户明确提出「OC 转 Swift / 模块 Swift 化 / 用 SwitchUI 重写某 OC 页」时，按本节执行。

### 总原则

| 原则 | 说明 |
|------|------|
| **业务对齐、UI 重做** | 以 OC 为**行为与数据规格**；界面用 SwitchUI **按视觉与交互仿写**，不是语法翻译 |
| **骨架来自样板** | 复制 `switchui-setting-list`（页）/ `bottom-alert-select` / `center-alert-form`（弹框），再挂 OC 里抽出的业务 |
| **禁止混搭 UI** | 同一页面禁止「半截 OC Frame + 半截 SwitchUI」；新 VC 内布局只走 `build()` |
| **禁止假迁移** | 禁止在 Swift 里用 `frame` / Masonry / YogaKit 复刻 OC 拼装；禁止引入 SwiftUI |
| **能复用则复用** | 多处共用的 OC Model/CMD/工具可暂留或 `@objc` 互调；**页面 UI 与编排必须 Swift + SwitchUI**（除非用户要求连 CMD 一并迁） |
| **入口可切换** | 路由 / Demo / 推送改为新 Swift VC；旧 OC 是否删除须在差异清单写明并经用户确认 |

### UI：SwitchUI 仿写规则

1. **先读懂 OC UI**：列出导航、列表/表单、底栏、弹框、空态，以及横竖屏与安全区处理。
2. **映射到 SwitchUI 树**：`navBarComponent` / `contentComponent`（`.scrollType(.scrolly)`）/ 底栏 `position`；弹框抄底部/中间弹框样板，勿在 VC 手搓遮罩动画（除非样板如此）。成块区块 / 多状态面板抽到 `View/`，VC 只组装。
3. **视觉对标**：文案、主色、行高、必填、开关等与 OC（或设计稿）一致；尺寸用 `BPoint` / 安全区；遵守「百分比一次减法」。
4. **交互对标**：点击、校验 Toast、键盘、成功回退等与 OC 等价；逻辑放 VM，不堆在 `build()`。
5. **不要**：把 `viewDidLoad` 里一串 `addSubview` 逐个改成 Swift；不要保留 OC 的 `setupUI` / `layoutSubviews` 拼装习惯；不要把整页叶子树堆进一个 VC 文件。

### 非 UI 分层建议

| OC 原有 | Swift 侧 |
|---------|----------|
| `*VC.m` 页面 | `*VC.swift`（SwitchUI 壳）+ 可选 `*VM.swift` + 成块 UI 的 `View/*.swift` |
| 页面内 Model | `Model/*.swift` 或暂用原 OC Model（桥接） |
| 仅本页 CMD | 可迁 `http-cmd-*` 样板；多页共用可暂留 OC CMD |
| 路由注册 | `routePattern` + `SwiftyLoad` + **`SwiftRouterClass.plist`** |
| 通知 / 委托 / Block | 优先闭包 / Rx；对外给 OC 用时保留 `@objc` 入口 |
| 埋点 / 权限 / 三方 SDK | 保持调用等价；可薄封装 |

### 转换步骤

```text
1. 澄清范围（整模块 / 单页 / 是否含 CMD）→ 输出「OC→Swift」差异清单
2. 盘点源文件：VC / View / Model / CMD / 路由 / 调用方
3. 复制 SwitchUI 样板间 → 落地 YCMath-iOS/VC/<模块>/
4. 从 OC 抽取业务规则写入 VM；UI 只绑数据与事件
5. SwitchUI 仿写界面与弹框；接断点 / 横竖屏 reloadUI
6. 改路由与入口；登记 plist；pbxproj 加入新文件
7. 行为对标手测 → 编译 + pitfall-search
8. 旧 OC：按清单保留或删除（删除前确认无引用）
```

### 行为对标手测（转换交付必含）

- [ ] 原路由 / 原入口能进到 **新 Swift 页**
- [ ] 主路径：展示 → 操作 → 校验 → 请求/保存 → 结果提示，与 OC 一致
- [ ] 横屏 / fold / Pad：可滚、底栏不挡、安全区正确
- [ ] 若有弹框：选值回填、方向变化不错位
- [ ] 调用方（列表进详情、H5 桥、通知）未断

### 差异清单禁止项（转换场景）

- 用 Swift 重写但 UI 仍 Frame/Yoga「平移」
- 不登记 `SwiftRouterClass.plist` 导致路由失效
- 擅自删除仍被引用的 OC 文件
- 扩大范围顺手重构无关模块
- 把整页实现贴进对话当「临时样板」而不复制 samples

## 接到需求时的默认流程

```text
澄清差异 →（若 OC→Swift）走转换专章 → 扫 pitfalls → 输出差异清单
  → 复制样板间 → 读 common + swift（源 OC 对照 objc 分册只读行为）
  →（命中则）专项 skill → 只改胶水点（含全量注释）
  → 编译+逻辑自检 →【踩坑检索】pitfall-search → 命中则按条修复 → 复检
  →【踩坑入库】若本回合有纠错：价值判定+查重+有价值才写
  → 交付说明
```

| 步骤 | 做什么 |
|------|--------|
| 1. 澄清 | 只要差异；转换任务先确认范围与旧 OC 处置 |
| 2. 清单 | 贴出差异清单（转换任务用 OC→Swift 扩展字段） |
| 3. 骨架 | 打开对应 `samples/<name>/`；转换任务 UI **必须** SwitchUI 样板 |
| 4. 规范 | `common` + swift；读 OC 源仅作行为规格 |
| 5. 专项 | 命中下表则加载专项（代码仍以样板间为准） |
| 6. 缝合 | 复制并替换清单中的差异；补齐类/枚举/方法/变量中文注释 |
| 7. 自检 | 编译 + 逻辑检查；有问题则 `pitfall-search` → 按命中条修复 → 复检 |
| 8. 入库 | 若本回合有「写错→改对」：价值判定 + 查重 + 有价值才写入 ui/biz pitfalls |
| 9. 交付 | 文件列表 + 相对样板/相对 OC 改了什么 + 编译 + 踩坑 + 对标手测 |

## 注释要求（强制细则）

适用于**本次新增文件**，以及**本次改动到的类型/成员**（未改动的存量代码不必为了注释而整文件补全）。

| 对象 | 要求 |
|------|------|
| 类 / 结构体 / 协议 | 类型上方 `///` 说明职责 |
| 枚举 | 类型说明 + **每个 case** 说明含义 |
| 方法 / 计算属性 | `///` 说明做什么；关键参数/返回值用 `- Parameter` / `- Returns`（复杂时） |
| 存储属性 / 实例变量 | 属性上方或同行尾注释说明用途 |
| 局部变量 / 常量 | 非显而易见的须注释；循环索引等极简名也要说明业务含义 |
| 语言 | **中文**；专有名词与 API 名可保留英文 |

反例：只写 `// 变量`、`// 方法`、`// TODO` 而无业务含义 → 不合格。

## 编译校验（强制细则）

1. **时机**：缝合完成、准备向用户说「做完了」之前。
2. **范围**：至少编译包含本次改动文件的 App target（如 `YCMath-Test` / 用户当前 scheme）。
3. **方式（按可用性优先）**：
   - 有 `xcodebuildmcp` → 用其编译/诊断接口；
   - 否则用 `xcodebuild`（指定 `-workspace`/`-project`、`-scheme`、`-destination`）；
   - 环境无法完整编过时：至少用可获得的诊断（如 `ReadLints` / 编译日志）排查**本次文件**，并在交付中写明「未能完整编过的原因」。
4. **失败处理（强制接踩坑检索）**：
   - 抽出与本次改动相关的错误信息 → 跑 `pitfall-search.py --error "…"`（或 `--error-file`）；
   - `APPLY_PITFALL` → **按命中条正确写法修复**，再复编译；
   - `NO_MATCH` → 常规修复；修通后走踩坑**入库**评估；
   - 循环直到本次相关错误消除，或确认错误与本次改动无关且已说明。
5. **逻辑自检**：即使编译通过，也须对照硬性约定做快速逻辑检查（高度一次减法、`SRow` alignContent、View 抽离、横屏可滚、路由 plist 等）；发现疑点同样先 `pitfall-search` 再改。
6. **交付必须写一句**：`编译：通过（scheme=…）` 或 `编译：未通过 / 未跑全量，原因=…`；并附 `踩坑检索：…`。

## 专项 Skill 路由

| 场景 | Skill | 骨架仍用 |
|------|--------|----------|
| SwitchUI 页 | `create-switchui-page`（流程 only，码出样板） | `switchui-setting-list` |
| **OC→Swift 转换** | 本 SKILL「OC→Swift 模块转换」+ `create-switchui-page` | `switchui-setting-list`（+ 弹框样板） |
| 网络 CMD | `create-http-command`（流程 only，码出样板） | `http-cmd-get` / `http-cmd-post` |
| H5 增强 | `add-h5-bridge-enhancement`（流程 + 样板 snippet） | `h5-bridge-rbusiness` |
| 登录插件 | `create-login-plugin` | （域内现有插件为对标） |
| AI 相机 | `maintain-ai-camera` | （域 fork，后续可加） |
| 播放器插件 | `write-video-player-plugin` | — |
| 断点适配 | `add-breakpoint-adaptation` | — |
| 底部/中间弹框 | `create-bottom-alert-view` / `create-center-alert-view`（流程 only） | `bottom-alert-select` / `center-alert-form` |
| HealthKit | `create-healthkit-endpoint` | — |
| OpenSpec | `openspec-*` | — |

## 工程地图

```text
YCMath-iOS/
├── VC/  HttpCommands/  Utils/RikiBusinessHandler/  Managers/  AppDelegate/  infoPlist/
```

## 实现时检查清单

- [ ] 已输出差异清单（OC→Swift 须含源入口 / UI 仿写策略 / 旧 OC 处置）
- [ ] 已复制样板间（或工程对标页），非从零组织
- [ ] **OC→Swift**：UI 为 SwitchUI 仿写（非 Frame/Yoga 平移）；行为对标手测已列
- [ ] SwitchUI：`build()` 集中；纵向主内容横屏可滚（`scrollType(.scrolly)` 或等价）
- [ ] SwitchUI：`"100%-N"` 只减一次；多块固定区先 `Float(a + b)` 再写入（禁止 `100%-a-b`）
- [ ] **View 抽离**：成块 UI 已落到 `View/` 独立类；VC 以组装为主，未堆整页叶子树
- [ ] Swift 路由页：已写入 `YCMath-iOS/SwiftHeader/SwiftRouterClass.plist`（类名字符串）
- [ ] CMD：无 Host；桥：全名 `RBusiness_*` + Map
- [ ] **改库**：若改了依赖库源码 → 根 `Podfile` 对应库已改为本地 `:path`；交付说明是否需 `pod install`
- [ ] **注释**：类 / 枚举(含 case) / 方法 / 变量均已中文注释
- [ ] **编译**：已校验；失败时已 `pitfall-search` 并按命中条修复后复检（或已说明无关环境错误）
- [ ] **踩坑检索**：写后自检已跑；交付含命中 ID / 未命中 / 无问题
- [ ] **踩坑入库**：本回合若有纠错 → 已价值判定；有价值则已 ADD/UPDATE；无价值或已有条则已说明
- [ ] 交付含：改了什么 / 没改什么 /（若改库）Podfile path / 编译结果 / 踩坑检索与入库 / 怎么进页手测（含横屏滚动；转换任务含对标项）

## 回答风格

说明：**抄了哪套骨架、差异清单里改了哪几项、（若转换）相对 OC 保留了哪些行为、编译是否通过、踩坑检索是否命中并修复、是否入库、怎么验**。环境问题与业务改动分开说。
