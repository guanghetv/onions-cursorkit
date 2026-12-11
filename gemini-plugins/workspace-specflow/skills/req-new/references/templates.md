# 需求目录模板

## metadata.yaml

```yaml
name: <中文显示名>
id: <english-keyword-slug>   # 稳定英文 kebab-case，创建后不变；供 openspec/脚本引用
module: <业务模块>
feishu_doc: <飞书文档链接>   # 兼容旧字段；与 feishu.doc_url 保持同步
figma: null
created_at: <YYYY-MM-DD>

# 飞书绑定。创建和按块同步见 references/feishu-write.md
feishu:
  doc_url: null              # 展示地址。在知识库时为 /wiki/<node_token>，否则为 /docx/<obj_token>。与 feishu_doc 同步
  doc_token: null            # 正文 obj_token。docs +fetch / +update 只用它
  wiki_token: null           # 知识库 node_token。不在知识库时留空
  created_at: null
  last_synced_at: null
  last_synced_stage: null    # skeleton | current | reconcile；旧值 v5/v9 只作历史
  last_synced_commit: null
  feishu_revision: null      # 最近一次同步读到的飞书 revision_id，不是基线
  v9_synced: false           # 旧字段。true 只表示曾经按 9 稿同步过，不再阻止 push

# 旧目录可能仍有 consistency。新流程不把飞书文末写成「文档状态」
consistency:
  status: unknown
  checked_at: null
  report_path: null
  source_commit: null

# 第一版 feature list 完成后写成 1，之后与清单同号。没有该字段的旧需求继续用 prd.md
spec_version: null
scope:
  confirmed: false
  confirmed_at: null
prototype:
  confirmed_version: null
  confirmed_at: null
review:
  last_result: null          # 无未关闭 P0 | 有未关闭 P0
  report: null               # 需求目录内报告路径
  feishu_revision: null      # 出口审阅钉死的主文档 revision_id
  detail_feishu_revision: null  # 详情子文档的 revision_id；无子文档时留空
  consistency: null          # pass | 未关闭矛盾摘要

prd:
  status: pending
  confirmed_at: null
  baseline:                  # 旧需求的发布基线。新流程的快照在 spec/vN/feishu-snapshot.md
    revision_id: null
    version: null
    row_revision_id: null
    snapshot: null
    published_at: null
  risk_precheck:             # product-requirement-risk-gate 维护；报告不进飞书
    last_result: null        # 不适用 | 待补信息 | 需调整 | 规则预检通过
    last_checked_at: null
    report: null

test_spec:
  status: pending
  confirmed_at: null
```

## 旧稿次怎么读

新建需求不再写 `prd.stage`、`prd.v5`、`prd.v9`。读到旧目录时：

- 已确认：`prd.status=confirmed`，或 `prd.stage=confirmed`，或 `prd.v9.status=confirmed`
- 基线快照：`prd.baseline.snapshot`，否则 `prd.v9.snapshot`，否则 `snapshots/` 里最新的 `prd-v9-*.md`，再否则最新的 `prd-v5-*.md`
- 基线 revision：`prd.baseline.revision_id`。旧目录没有该字段时，不把当前飞书正文当成已发布基线


## prd.md（空骨架）

`/req-new` 只写下面这一版。飞书标题和 `metadata.name` 用同一句需求名。目录名从这句按 `SKILL.md` Step 2 清洗，最长 30 字，可以比 name 短。概述用用户原话写成一段。版本表只有表头。没有链接就不写资源行。不写埋点、风险、人员与排期和文末工程信息。

```markdown
# <需求名称>

## 版本变更记录

| 版本 | 更新日期 | 更新内容 |
| --- | --- | --- |

## 需求概述

<谁在什么场景遇到什么问题，本次要改变什么。用用户原话写一段。>

## 需求详情
```

## test/test-spec.md（空模板）

```markdown
# 测试用例：<需求标题>

> 来源产品 spec: requirements/<中文目录名>/prd.md
> 确认时间: YYYY-MM-DD

## MODULE-1: <待定>

### 场景: <描述性标题>
**测试类型**: 功能测试
**覆盖端**: 待定
**前置条件**:
- 待定
**操作步骤**:
1. 待定
**预期结果**:
- 待定

## 兼容性 & 回归

（待填写）
```

## 目录结构

```
requirements/<中文目录名>/
  ├─ prd.md
  ├─ metadata.yaml
  ├─ snapshots/           （含 .gitkeep）
  ├─ prototypes/          （含 .gitkeep）
  └─ test/
       └─ test-spec.md
```

**命名规则**：目录名为清洗后中文；`metadata.id` 为英文关键词 slug（创建后不变）。重名消歧：`-2`、`-3`… 或 `-MMDD`。
