# 项目规范索引（rules/）

按语言分册阅读，避免 Swift / OC 示例混读导致写错。

| 文件 | 何时读 |
|------|--------|
| [common.md](common.md) | **每次必读**：总则、选型、库对照、约定 |
| [swift.md](swift.md) | 写 **Swift** |
| [objc.md](objc.md) | 写 **Objective-C** |
| [full.md](full.md) | 冷门 API **按节跳读**，禁止默认通读 |
| [../switchui/document.md](../switchui/document.md) | SwitchUI API |
| [../samples/switchui-setting-list/](../samples/switchui-setting-list/) | SwitchUI 设置/列表骨架 |
| [../samples/http-cmd-get/](../samples/http-cmd-get/) | GET CMD 骨架 |
| [../samples/http-cmd-post/](../samples/http-cmd-post/) | POST CMD 骨架 |
| [../samples/h5-bridge-rbusiness/](../samples/h5-bridge-rbusiness/) | H5 增强片段 + Map |
| [../samples/bottom-alert-select/](../samples/bottom-alert-select/) | 底部选项弹框 |
| [../samples/center-alert-form/](../samples/center-alert-form/) | 中间输入弹框 |
| [../samples/ui-swift-best-practice.md](../samples/ui-swift-best-practice.md) | UI 铁律/清单（辅助） |

## Agent 选用规则

1. 先输出 **差异清单**（见 `ycmath-ios-dev-assistant/SKILL.md`）
2. 先 `Read` **rules/common.md**
3. 新建页 → 复制 `switchui-setting-list`；CMD → get/post；H5 → `h5-bridge-rbusiness`
4. 再读 **swift.md** 或 **objc.md**；不够再局部翻 switchui/full
5. **禁止**有样板时从零发明组织方式；**禁止**通读 full
