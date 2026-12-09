# 代码模式（样板间）— 骨架层

> 核心问题：**「有没有类似的代码可以抄？」**  
> 规范 = 装修手册；样板间 = 可复制的真实代码文件。Agent 做**缝合**，不做从零发明。

## 开写前

1. 在对话中输出 **差异清单**（见上级 `SKILL.md`）  
2. 打开下表对应目录的 `README.md` + 源码  
3. 复制到工程后只改清单中的胶水点  

## 当前样板间

| 目录 | 场景 |
|------|------|
| [switchui-setting-list/](switchui-setting-list/) | SwitchUI 设置/列表页（VC+VM） |
| [http-cmd-get/](http-cmd-get/) | 无参 GET `YCMathRequest` |
| [http-cmd-post/](http-cmd-post/) | 带参 POST + 可选 Response Model |
| [h5-bridge-rbusiness/](h5-bridge-rbusiness/) | RBusiness 方法片段 + Map 条目 |
| [bottom-alert-select/](bottom-alert-select/) | 底部选项弹框（`YCBottomAlertBaseView` 子类） |
| [center-alert-form/](center-alert-form/) | 中间输入弹框（`YCCommonCenterAlertBaseView` 子类） |
| [ui-swift-best-practice.md](ui-swift-best-practice.md) | 铁律/反例（辅助，非骨架） |

工程对标页：`YCPrivateAndSecurityVC`、`YCAccountSettingVC` 等。

## 读序

```text
差异清单 → samples/<骨架> 代码 → rules/common + swift|objc
         →（需要时）switchui/document 或 full 局部章节
```

**禁止**默认通读 `rules/full.md`。
