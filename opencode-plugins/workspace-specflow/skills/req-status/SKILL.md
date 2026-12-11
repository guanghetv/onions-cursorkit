---
name: req-status
description: >-
  看进度、做到哪了、需求进度、req-status 时使用。只读。
  说明停在哪，并给出下一条技能。Triggers in specs repo with requirements/ directory.
---

# /req-status — 需求进度总览

## 前置条件

- 当前项目是 specs 仓库（含 `requirements/` 目录）

## 流程

### Step 0: 确保 specs 仓库最新

提示用户 `git pull`。若 behind remote，**必须先提示 pull**。

### Step 1: 扫描需求层

扫描 `requirements/` 下所有子目录的 `metadata.yaml`（跳过 `snapshots` 等非需求目录；兼容中文目录名与既有英文目录）。

收集：

- 目录名（中文或英文）
- `metadata.name`、`metadata.id`（slug）
- `spec_version`。没有该字段时按旧需求，继续看 `prd.md`
- `scope.confirmed`、`prototype.confirmed_version`
- `feishu.doc_url`、`feishu.feishu_revision`
- 是否存在 `spec/vN/feature-list.md` 与 `spec/vN/feishu-snapshot.md`
- `review.last_result`、`review.report`、`review.feishu_revision`、`review.consistency`
- `prd.risk_precheck.last_result` 与报告路径
- `prd.status`、`prd.baseline.revision_id`（只用于还没有 `spec_version` 的旧需求）
- `test_spec.status`

### Step 2: 输出

```
需求进度总览

订单退款流程优化（id: order-refund-flow-opt）
  PRD:     pending
  基线:    —
  风险预检: 需调整 (2026-09-16T12:00+08:00) → prototypes/prd-risk-precheck.md
  发布前检查: unknown
  测试用例: pending

contract-subject-tree（id: contract-subject-tree）
  PRD:     confirmed (05-20)
  基线:    revision 681 → snapshots/prd-v9-2026-05-20.md
  测试用例: confirmed
```

**显示规则**：

- 主标识：`name` 或目录名（中文优先）
- 辅助：`id: <slug>`
- 已有 `spec_version`：写出版本号、范围是否确认、原型确认的版本、飞书 revision 是否新于最近一版快照、审阅报告路径、法务预检结论。已有清单之后不再读 `prd.md`。飞书 revision 比最近一版快照新，就说明有手改还没记版本。下一条技能按 `rules/product-routing.mdc` 给出
- 没有 `spec_version`：仍按旧需求显示 `prd.status` 和 `prd.baseline`。不显示 5 稿 / 9 稿。另报当前飞书 revision 是否等于 `review.feishu_revision`；不等则提示出口钉死已失效，同步飞书前需重审
- 出口钉死：有 `review.feishu_revision` 时写出；与当前飞书不一致则标明「需整组重跑出口」
- 风险预检：优先读 `prd.risk_precheck`；否则若存在 `prototypes/prd-risk-precheck.md` 则列路径
- 测试用例：继续读 `test_spec.status`。这是测试技能的状态，不改测试技能本身

## 约束

- 只读，不修改文件
- `_archive/` 不在扫描范围（D16）
