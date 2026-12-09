# Swift UI 辅助说明（非骨架本体）

> **真正的样板间代码在**：[switchui-setting-list/](switchui-setting-list/)（`.swift` 文件）。  
> 本文只补充铁律、清单与反例；**开发时优先复制 `switchui-setting-list` 骨架**。

配套：`../rules/common.md` → `../rules/swift.md` → 样板间代码 →（需要时）`../switchui/document.md`。

---

## 铁律：UI 写到一块（对齐鸿蒙 ArkTS）

1. **一棵树**：`build()` 是页面 UI 唯一根；`*Component()` 必须由 `build()` 组装。  
2. **一处组装**：`createUI()` = `build()` → `addSubview` → `layout` → bind。  
3. **刷新不拆散**：`reloadUI` 改锚点或整树重建。  
4. **业务下沉**：点击与请求在 `VM`。

| ArkTS | SwitchUI |
|-------|----------|
| `build() { … }` | `build() -> SContainer` |
| `@Builder` | `xxxComponent()`（仍挂在 build 上） |

---

## 胶水工作流（对照）

```text
❌ 从零写：手写一堆状态 + 内联布局组织，功能对、风格不对 → CR 打回
✅ 抄样板：复制 VC/VM 骨架 → 换 routePattern / 标题 / titles / didTapItem
```

工作量应 **正比于需求差异度**，而非页面复杂度。

---

## 交付前清单

- [ ] 已复制最接近样板间，而非从零组织文件
- [ ] 仅 SwitchUI；UI 集中在 `build()` 树
- [ ] 类名 `YC…`；路由 / 横竖屏 / 安全区已接
- [ ] `[weak self]`；VM 不持有 VC
- [ ] 只改业务差异点

## 反例

| 反例 | 应改为 |
|------|--------|
| Plan / 对话里内联 200 行「临时样板」 | 指向 `samples/switchui-setting-list` |
| 分散 `setupNav` / `setupList` | `build()` 一棵树 |
| 另起状态/组合方式（规范组件都用对了） | 与样板间组合方式一致 |
| `import SwiftUI` | `SwitchUI` |
