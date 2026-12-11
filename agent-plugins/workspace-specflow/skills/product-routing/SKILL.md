---
name: product-routing
description: "产品在办需求但没有点名具体技能时先读。把中文说法对应到英文技能，并拦住用错阶段的入口。. Apply whenever relevant in this session."
---

# 产品技能编排

产品没有点名英文技能时，先用下表选择，再读那个技能的全文。本规则不写需求正文。不能跳过范围确认、原型确认或先读飞书最新正文。一句话里有两件事时拆开做，先做完一件再停下。意图不清楚时，只列出两条技能给产品选。

| 产品这样说 | 进入 |
| --- | --- |
| 新建需求、建一个需求 | `req-new` |
| 确认范围、这期做什么、不做什么 | `prd-discovery` |
| 做原型、改原型 | `prd-deliver` |
| 走查原型、点一遍、原型和需求对不对 | `prd-prototype-review` |
| 写需求、改需求、改文档 | `prd-write` |
| 同步飞书、写到飞书 | `prd-deliver` |
| 出产品清单、功能清单、feature list | `prd-feature-list` |
| 写埋点、埋点口径 | `prd-tracking` |
| 审需求、审一下 | `prd-review` |
| 法务预检、过一下法务 | `product-requirement-risk-gate` |
| 查功能、现有功能怎么做的 | `prd-knowledge` |
| 看进度、做到哪了 | `req-status` |

评审会、讲解提纲、评审地图：说明本期不做。

`prd-write` 还没有 feature list 时只改 `prd.md`。已有清单时先读飞书最新正文，只改命中的块再写回。`prd-deliver` 的同步飞书只在还没有清单时把 `prd.md` 按块写入飞书。已有清单后再说同步飞书，就停，并改走 `prd-write`。

阶段、章节、出口和正反例以 `references/v3-overrides.md` 为准。测试说明仍走 `qa-spec`、`qa-sync-xmind`、`qa-execute`。
