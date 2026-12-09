---
name: create-switchui-page
description: 快速创建标准的 SwitchUI 声明式页面，包含 VC + VM 结构、路由注册、横竖屏适配支持。在用户需要创建新页面、新功能模块、设置页面时使用。触发词：创建页面、新建 VC、SwitchUI 页面、声明式 UI。
---

# 创建 SwitchUI 页面

为 YCMath-iOS 创建符合规范的 SwitchUI 页面。**代码唯一真相是样板间**，本 skill 只规定流程与胶水点，禁止用下文「对照片段」替代样板间完整 `.swift`。

## 前置检查

1. **输出差异清单**（模板见 `ycmath-ios-dev-assistant` SKILL）
2. **复制样板间**（不走 MCP）：
   - 骨架：`ycmath-ios-dev-assistant/references/samples/switchui-setting-list/`
     - `VC/YCFeatureDemoVC.swift`
     - `VM/YCFeatureDemoVM.swift`
   - 规矩：`references/rules/common.md` + `swift.md`
   - 按需：`samples/README.md`、`switchui/document.md`
3. **询问用户**（未提供时）：
   - 页面类名（如 `YCUserProfileVC`）
   - 功能简述
   - 是否要 VM（默认是）/ 路由（默认是）
   - 落地目录（默认 `YCMath-iOS/VC/<模块>/`）

## 目录结构

**标准（VC + VM）** — 与样板间一致：

```text
YCMath-iOS/VC/<模块>/
├── VC/YC页面名VC.swift      # 壳：导航 + 组装独立 View + 绑定
├── VM/YC页面名VM.swift
└── View/                    # 成块 UI 尽量抽独立类（见 ycmath-ios-dev-assistant）
    └── YC…View.swift
```

可选再加 `Model/`。仅 VC、无列表时仍以样板 VC 为底，删掉列表相关胶水即可，**不要**另起一套 `setupXxx` 组织方式。成块 UI（卡片/状态面板/表单段等）**尽量**落到 `View/`，勿堆满 VC 的 `build()`。

## 创建步骤（缝合，非手写）

1. 复制样板 `YCFeatureDemoVC.swift` / `YCFeatureDemoVM.swift` 到目标目录并改文件名
2. 全局替换类名：`YCFeatureDemo*` → 真实名；`@objc(...)` 同步改
3. **只改胶水点**（见下表）；其余结构原样保留
4. 需要 Model 时按邻近模块新建，不塞进 VC 的 `build()`
5. 成块 UI 抽到 `View/YC…View.swift`，VC 只组装与绑定（对齐主助手「VC 内 View 抽离」）
6. 交付：文件列表 + 相对样板改了什么 + 手测进页路径

### 胶水点（只改这些）

| 位置 | 改什么 |
|------|--------|
| 类名 / 文件名 / `@objc` | `YCFeatureDemo*` → 真实模块名 |
| `routePattern()` | 真实 deep link 名（→ `ycmath://yangcong345.com/<pattern>`） |
| `SwiftRouterClass.plist` | **必须**追加 `@objc` 类名字符串（如 `YCAddressEditVC`），否则路由不生效 |
| 导航标题 | `navBarComponent` 内标题文案 |
| `YCFeatureDemoVM.titles` / `loadData` | 真实数据或 CMD |
| `didTapItem` / `bindAction` | 真实跳转、埋点、弹框 |
| `config(routeParameters:)` | 路由入参解析（无则留空） |

### 禁止改动（与样板保持一致）

- `createUI` → `build()` 挂树方式
- `reloadUI` + 安全区 / 横竖屏模式
- UI 分散到 `viewDidLoad` / 多个 `setupXxx` / 生命周期里 `addSubview`
- 另起一套状态管理或把布局写进 VM

## 流程检查清单

- [ ] 已输出差异清单
- [ ] 已 `Read` 样板间两个 `.swift`，非凭记忆/本 skill 旧模板生成
- [ ] UI 只在 `build()` 及由其调用的 `*Component()`；成块 UI 已抽 `View/`（若适用）
- [ ] 路由：`YCRouterHandlerTargetProtocol` + `swiftyLoad` + **`YCMath-iOS/SwiftHeader/SwiftRouterClass.plist` 已登记类名**（需要时）
- [ ] 纵向主内容：`.scrollType(.scrolly)`，横屏可滑到页底
- [ ] 闭包 `[weak self]`；注释中文精炼

## 关键点（查阅，非代码源）

| 主题 | 去哪看 |
|------|--------|
| 样板完整实现 | `samples/switchui-setting-list/` |
| SwitchUI API | `references/switchui/document.md` |
| 断点 / 安全区 | `rules/swift.md` + skill `add-breakpoint-adaptation` |
| 工程对标页 | `YCPrivateAndSecurityVC`、`YCAccountSettingVC` |

常用容器：`SStack` / `SRow` / `SColumn` / `SBlank`。尺寸：`iPad ?`、`ScaleW`/`ScaleH`、百分比字符串。

## 示例

**请求**：「创建一个用户设置页面」

1. 差异清单：样板 `switchui-setting-list`；改类名 `YCUserSetting*`、标题、行数据与点击
2. 复制骨架 → `YCMath-iOS/VC/YCUserSetting/VC|VM/`
3. 只改胶水点；手测：路由进页、横竖屏、返回
