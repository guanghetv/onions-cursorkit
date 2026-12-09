# SwitchUI 设置/列表页样板间（代码骨架）

> **不是文档片段**，是一套可复制的 Swift 文件。Agent / 开发者应**复制骨架 → 替换业务差异**，而不是从零按规则手写组织方式。

## 文件

```text
switchui-setting-list/
├── README.md
├── VC/
│   └── YCFeatureDemoVC.swift   # 路由 + 横竖屏 + build() 一整棵 UI 树
└── VM/
    └── YCFeatureDemoVM.swift   # 数据 / 点击业务（无布局）
```

落地到工程：

```text
YCMath-iOS/VC/<YourModule>/
├── VC/YCYourPageVC.swift          # 壳：导航 + 组装独立 View + 绑定
├── VM/YCYourPageVM.swift
└── View/                          # 成块 UI 独立类（尽量抽离，勿堆满 VC）
    └── YCYourXxxView.swift
```

## 只改这些（胶水点）

| 位置 | 改什么 |
|------|--------|
| 类名 / 文件名 | `YCFeatureDemo*` → 真实模块名 |
| `routePattern()` | 真实 deep link 名 |
| `SwiftRouterClass.plist` | 追加类名（如 `YCFeatureDemoVC`）→ `YCMath-iOS/SwiftHeader/SwiftRouterClass.plist` |
| 导航标题 | `navBarComponent` 里 `"功能标题"` |
| `titles` / `loadData` | 真实数据与 CMD |
| `didTapItem` | 真实跳转 / 埋点 |

**不要改**：`createUI` → `build()` 的挂树方式、`reloadUI` 与安全区模式；主内容区保留 `.scrollType(.scrolly)`（横屏可滚）。

## 对照工程内真页

结构对齐：`YCPrivateAndSecurityVC`、`YCAccountSettingVC`（含 `scrollType(.scrolly)`）。

## 反例

- 功能对了，但把筛选/列表/状态全堆一个文件里另起一套组织 → CR 打回  
- 多个 `setupNav` / `setupList` 分散拼装 → 违反「UI 写到一块」
- 整页多状态大树全写在 VC 的 `build()` → 违反「VC 内 View 抽离」，应落到 `View/`
