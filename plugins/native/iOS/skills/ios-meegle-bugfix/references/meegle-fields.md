# Meegle 缺陷字段（ycapp / issue）

空间：`simple_name=ycapp`，`project_key` 以 `project search` 为准。工作项类型：`issue`。

## 过滤与识别

| 用途 | 规则 |
|------|------|
| iOS 标题标记 | 标题匹配 `[I]` 或 `【I】`：`[\[【]\s*I\s*[\]】]` |
| 待修状态 | `work_item_status.name == "待修复"` |
| Bug 端分类 | `bug_classification` → label `iOS` / value `ios`（辅助） |

## 修复常用 field_key

| field_key | 名称 | 用途 |
|-----------|------|------|
| `field_eb1e79` | App_name | 选主工程 |
| `field_e74640` | 复现步骤 | 定位与验证 |
| `field_3c0df2` | 预期结果 | 验收标准 |
| `field_6ca273` | 实际结果 | 对比现状 |
| `planning_sprint` | 规划迭代 | 分支名中的版本号 |
| `priority` | 优先级 | 排序/摘要 |
| `bug_classification` | Bug端分类 | 二次确认 iOS |

## App_name option（节选）

| option_name | option_id | 主工程 |
|-------------|-----------|--------|
| 洋葱学园 | `oy7nxxtzq` | YCMath-iOS |
| 教师版 | `5vpjpmcxe` | onionTeacher-iOS |
| 合作校 | `87m72alpo` | onionschool-ios |

## 推荐查询

```bash
meegle workitem get \
  --work-item-id '<ID>' \
  --project-key ycapp \
  --fields '["name","priority","bug_classification","field_eb1e79","field_e74640","field_3c0df2","field_6ca273","planning_sprint"]' \
  --format json
```

需要全量字段时用 `fields='["_all"]'`，且 `page_size` 走 `--params '{"page_size":100}'`（避免 CLI 把数字序列化成字符串）。

## 默认视图

用户最初提供的缺陷视图：

- URL kind：`view_issue`
- `view_id`：`UMuTxtRVR`
- `simple_name`：`ycapp`
