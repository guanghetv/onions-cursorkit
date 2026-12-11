# 飞书写入规程

本文件不是产品技能。`req-new` 创建空文档、`prd-deliver` 按块同步时读取。用户说同步飞书、发布或写需求时，先进入 `rules/product-routing.mdc`，不要把本文件当成入口。

章节结构、6000 字子文档、版本表和文末禁令以 `references/v3-overrides.md` 为准。不要使用 MODULE 章节图，不要写文末「文档状态」，不要给句子标红，不要把同步飞书写成版本发布。

下面保留 token、XML、按块写入、禁止整篇覆盖和评论保护。与 v3 冲突的旧句子忽略。

# 飞书按块写入

## 定位

- 用户说同步飞书时进入 `prd-deliver`，不要把本文件当成入口。
- **写入步骤不做「能否开工 / 一致性通过」结论。**
- 还没有 feature list 时，本地 `prd.md` 是写作底稿，飞书按块同步。已有 feature list 后，飞书是底稿。
- **飞书文档已有内容时禁止整篇覆盖**。XML 只是内容格式，**不等于**整篇覆盖。空文档首次创建除外。
- **飞书写入默认 XML**（`--doc-format xml`）。
- **增量失败策略 = A**：定位失败 / revision 冲突时 **STOP 询问用户**，禁止改成整篇覆盖。

## 谁调用哪一段

| 段落 | 谁调用 |
|---|---|
| `create` | `req-new` 创建空文档。已有文档时不要覆盖 |
| `push` | 还没有 feature list 时，由 `prd-deliver` 按块写入。不记版本，不发群通知 |
| `pull` / `reconcile` | 还没有 feature list 时，把飞书手改拉回覆盖 `prd.md` |
| `rebind` | 产品确认更换飞书文档时 |

## 前置

1. 当前为 specs 仓；定位 `requirements/<目录>/`（含 `prd.md`、`metadata.yaml`）。
2. `lark-cli` 可用；优先 `--as user`。执行前：`lark-cli auth status`；缺 scope 时用 `lark-cli auth login --scope "..." --no-wait --json`，展示 `verification_url` 与二维码，等用户完成后再继续。
3. 文档操作使用当前 CLI 支持的 `docs +fetch` / `+create` / `+update` 与 drive 上传能力；正文**独立配图**可用 `+media-insert`；**示例图单元格 / 表格单元格 / callout 内禁止** `media-insert`（见「图片」硬规则）。参数以本机 `lark-cli docs --help` 为准。
4. 除 `create`/`rebind` 外，必须已有 `metadata.feishu.doc_token`。缺失时按「同一文档的 wiki 与 docx」从 `feishu_doc` / `doc_url` 解开后写回，禁止只取 URL path 最后一段当作 `doc_token`（知识库地址会解错）。`doc_token` 是正文 `obj_token`。`docs +fetch` / `+update` 只用它，不用知识库节点 token。

## 同一文档的 wiki 与 docx

知识库里打开的地址是 `/wiki/<node_token>`，正文读写地址是 `/docx/<obj_token>`。同一份文档会同时有这两个 token。项目卡「需求文档」常保存知识库地址，本地创建时先拿到 docx 地址。

绑定和换绑前，对当前地址执行一次：

```bash
lark-cli wiki +node-get --node-token "<url>" --format json
```

host 先转成小写，去掉 query 和 fragment。展示地址沿用这个 host。

- 成功且有 `obj_token`：`doc_token` = `obj_token`。有 `node_token` 时 `wiki_token` = `node_token`，`doc_url` 与 `feishu_doc` 写成 `<host>/wiki/<node_token>`。没有 `node_token` 时 `wiki_token` 留空，展示地址写成 `<host>/docx/<obj_token>`。
- 命令失败，且输入路径是 `/docx/` 或 `/doc/`：文档不在知识库。`wiki_token` 留空，展示地址保持这条 docx URL，`doc_token` 取 path 最后一段。
- 命令失败，且输入路径是 `/wiki/`，或鉴权、网络失败：不要猜 token。创建和换绑停止并写明原因。已经在用的 `doc_token` 继续给正文读写。

`doc_url`、`feishu_doc` 和本地 `prd.md` 末尾「飞书文档」写展示地址。这一节不上传。历史目录不批量改，下次创建、换绑或发布时补齐。

## 写入格式硬规则（XML）

1. **`create` / `push` 一律 `--doc-format xml`**（CLI 默认即 xml 时也须显式按 XML 组织内容）。不要补插文末机器区。
2. **禁止**用 markdown 作为默认创建/推送格式；仅当用户明确要求「导入 Markdown」且接受样式降级时，才可例外，并在输出中标明。
3. 本地 md 的 `> [!IMPORTANT]` / `> [!NOTE]` / `> [!WARNING]` **必须**转为飞书 `<callout>`（勿原样贴成引用段）。
4. 表头加 `background-color="light-blue"`；关键关注用红/橙 callout；回归用蓝/灰 callout。
5. 需求详情的说明格**建议**拆成有序列表 / 分节 / 多行结构化块，按规则、状态、异常组织。**禁止**为凑格式再写一遍验收 checkbox。出现整格纯文字墙时 **warning 告警（不阻断 push）**。不按 MODULE 章节图拆行。
6. 复杂流程优先 `<whiteboard type="mermaid">`。**禁止**把已有画板静默降级为 `<pre>`/`<code>` 文本箭头图。

## 飞书排版与读写规程（本技能内建）

写入或更新飞书可读内容时，**直接按下列规则执行**（不另调外部 `/fs-doc` 命令名，但**排版质量须达到同等可读**）：

**文风**

- 飞书需求文档正文写法以 `产品组PRD写作规范.md` 为准（来源 [产品组 PRD 写作规范 V1.0](https://guanghe.feishu.cn/docx/Cqtqd9BxJoUYAFxbXFocp2qYnWd)）。章节以 `v3-overrides.md` 为准。
- Agent 禁令以 `../rules/agent-hard-rules.mdc` 为准。更新飞书文档时禁止删除已有评论；查询现有实现时必须先调用 `user-codewiki-mcp` 的 `search_wiki`。
- 用户可见正文用简体中文；专有名词/代码/路径保持英文。
- 简洁直接；重要段结论前置（callout 或短结论段）。
- 多维信息优先表格；流程/分支用 Mermaid 画板。必须注意的规则可以放在对应说明格的 callout 里。不单列风险核查。
- 契约段连续正文超过 6 行（裸段落）或说明格整格文字墙：**warning 告警并建议拆成列表/表/callout，不阻断本次 push**。
- 只改目标区块，保留他人未改内容。

**视觉**

- 表头 `light-blue`；关键/风险列可用 light-orange / light-red。
- callout：红=必须/阻塞；蓝=主链路/信息；橙=待确认；绿=可选；灰=机器维护区。
- 宽页表格总宽约 1170–1190；短列窄、说明列宽；三列可参考 `110 + 530 + 530`。

**读写步骤**

1. 改前：对目标范围 `docs +fetch`，需要定位时用 `--detail with-ids`。定位可以先看局部，比对和写入前必须拿到需求概述、需求详情和埋点需求（若有）的全文，尤其每个说明格。截断或只剩开头和结尾，视为没读完，停止，不得当成没有差异。`revision_id` 跳号不是插入图片。
2. 改时：仅 `str_replace` / `block_replace` / `block_insert_after` / `block_delete` /（画板）`docs +whiteboard-update`；内容用 **XML**。表格/callout 内图片**不得**用 `media-insert`（见「图片」硬规则）。
3. 结构写尽量带精确 `revision`；冲突 → **STOP**（策略 A），重新 fetch 对账后等用户决定；**禁止**改用 `latest` 盲重试，**禁止**整篇 `overwrite`。
4. 改后：再 fetch；确认目标存在、邻接未误删、表格/画板/callout 结构正常；并跑「写后自检」。
5. 输出必须列出本次实际使用的 `docs +update --command …` 清单；文档已有内容时，清单中出现 `overwrite` → **判定失败**。

## 文档分区（人读优先，禁止裸 BEGIN/END）

正文按 `references/v3-overrides.md` 的章节写在前面。版本行只由 `prd-feature-list` 追加。新文档不写文末机器区，不标红。

**硬禁令**：禁止在飞书正文出现裸文本  
`[PRD-SYNC:…:BEGIN]` / `[PRD-SYNC:…:END]`（严重影响可读性）。

旧稿里的文末「文档状态」和心跳码不再维护。新文档不写这块，也不要按旧四态去改 emoji 或校验行。

### create 时 XML 骨架（示意）

标题等于 `metadata.name`。正文与 `skills/req-new/references/templates.md` 的空骨架一致：版本变更记录（只有表头）、需求概述、需求详情。不写文末「文档状态」，不预置埋点、风险和人员与排期。

```xml
<title>需求名称</title>
<h2>版本变更记录</h2>
<table><thead><tr><th>版本</th><th>更新日期</th><th>更新内容</th></tr></thead><tbody></tbody></table>
<h2>需求概述</h2>
<h2>需求详情</h2>
```

新文档不要追加「文档状态」。旧文档里已经有这块时，不要把它改成通过，也不要为了本流程补一块。

**存量兼容**：若文档仍含旧版裸 `[PRD-SYNC:…:BEGIN/END]`，删掉裸 marker，禁止整篇覆盖。不要把分开的旧块合并成新的「文档状态」。已有「评审修改记录」且表内有文字时，先把非空行摘进本次结果，再删掉该区；不写入版本表。

## 章节与同步单元

章节以 `references/v3-overrides.md` 为准：资源、版本变更记录、需求概述、需求详情、埋点需求（有内容才有）。按这些标题做块级更新。不使用 MODULE 章节图。

## 安全硬约束

违反任一条 → **停止写飞书**。

1. **文档已有内容时禁止整篇覆盖**，包括 `overwrite`、清空重写、用新正文替换整篇。即使用户要求「整篇重建 / 全文覆盖」也不执行，改为局部更新。空文档首次 `create` 不受此限。已有飞书评论仍禁止删除；评论或被评论的正文确实要删时，须单独说明并得到用户第二次明确确认。  
   **增量失败不得降级为 overwrite**（策略 A：STOP 询问）。
2. 禁止静默覆盖：用户未确认的需求概述改动、已有 whiteboard、远端与本地同一说明格都改过时的任一侧。
3. 禁止把本地绝对路径写入飞书；禁止上传无关图片。
4. 缺 `space:folder:create` 等必要 scope 时不得静默降级到云盘根目录（除非用户明确同意并在输出标明）。
5. 未确认不得把 reconcile 结果写入 `prd.md`。
6. 本技能不得输出「一致性通过 / 可开工」。
7. **禁止**写入裸 `[PRD-SYNC:…:BEGIN/END]`；**禁止**默认 markdown 写飞书。
8. **禁止**用 `<pre>`/`代码块箭头图` 顶替或删除已有流程图画板后宣称同步成功。
9. **禁止**删除已有飞书评论、回复、reaction 和评论锚点。评论内容或被评论正文确实要删除时，须得到用户第二次明确确认；只同意更新或重建不够。

**稿次**

5 稿 / 9 稿已取消。`push` 不区分 `--stage v5|v9`。传入这些参数时忽略，并在结果里说明。

不因为正文仍有「背景」「价值」而拒绝推送。`feishu.v9_synced=true` 只表示旧数据曾经按 9 稿同步过，不阻止本次 push。

push 成功后写 `last_synced_stage=current`，并记录读到的 `feishu_revision`。这不是版本。版本快照只由 `prd-feature-list` 写入 `spec/vN/feishu-snapshot.md`。

## 增量同步策略（module-row）

- 首次 `create`：允许整篇创建骨架（**XML**）并生成 manifest（此为新建，不是对已有文档的 overwrite）。
- 已有文档：比较「当前飞书」与「本地最新 prd」，manifest 只作 block/图片/画板缓存，不作唯一真相。
- 普通契约章节：优先最小段落 `block_replace` / `str_replace`，写入内容为 **XML 片段**（局部内容仍用 xml，不是整篇覆盖）。
- 需求详情：说明格拆成列表/分节；表格行级增删改；示例图格走下方「图片」硬规则（**禁止**用 `media-insert` 填单元格）。
- 单元 hash 须含图片文件 sha256，不只比路径。
- 远端手工改动与本地同 unit 均变 → 报告冲突，不静默覆盖。
- **定位不到目标 block / revision 冲突 / 局部写入失败** → **STOP**，展示失败 unit 与可选方案（重试 fetch / 用户手工指定 block）。文档已有内容时**禁止**整篇重建或 `overwrite`。

## 流程图 / 画板保活

| 场景 | 必须做法 |
|---|---|
| 本地有 Mermaid / 主流程源，飞书尚无画板 | 插入 `<whiteboard type="mermaid">…</whiteboard>` |
| 飞书已有 whiteboard | **不得删块用文本顶替**；用 `docs +whiteboard-update` 或仅 `block_replace` 该画板块 |
| Mermaid 写入/渲染失败 | **保留旧画板**（若有）+ warning；**禁止**降级为 `<pre>` 后标成功 |
| Manifest | 记录 `unit → board_token / block_id / mermaid_hash`；hash 不变则跳过 |

保护白名单（普通 `push` 永不碰）：已有 whiteboard、人工插图、评论锚点。不要整节清空需求概述。不要为了同步去改版本表，版本行只由 `prd-feature-list` 追加。不要新建或重置文末「文档状态」。

## 图片（硬规则）

> 事故根因备忘：`docs +media-insert --selection-with-ellipsis` 命中表格/callout 内文本时，图片会落到**顶层祖先块外**；上传成功 ≠ 位置正确。示例图所在的单元格不得用该命令「凑合插入」。

### 决策树

| 目标位置 | 唯一首选 | 禁止 |
|---|---|---|
| 示例图单元格 / 任意表格单元格 / callout 内 | `docs +update --command block_replace`（或单元格内可接受的 `block_insert_after`）写入 `<img …/>` | `docs +media-insert`（含 `--selection-with-ellipsis` / `--before`） |
| 正文独立配图（非表格、非 callout） | `docs +media-insert --file`（默认可追加末尾） | 用独立块冒充「已进入图示列」 |

### 表格「图示」列写法

1. 在需求目录为 cwd，用相对路径（**推荐** `path="@./…"`；勿写本机绝对路径）：

   ```bash
   # cwd = requirements/<需求目录>/
   lark-cli docs +update --doc <doc_token> --as user --doc-format xml \
     --command block_replace --block-id <图示单元格内段落/块 id> \
     --content '<img path="@./images/xxx.png" width="320" caption="说明"/>'
   ```

2. 多图可同一单元格连续多个 `<img …/>`。
3. `path` 报 `2127` / Invalid local resource path 时的 fallback（按序，**不得跳到表格外**）：
   1. 确认 cwd 正确，改用 `@./相对路径`
   2. 若已有上传 token：`<img src="<file_token>" …/>` 回填**同一单元格**
   3. 仍失败 → **STOP**，报告失败 unit；**禁止**降级为「先 `media-insert` 到表格外再口头说明」
4. 可选：先 `drive +upload` 到需求同名文件夹拿 `file_token`，再以 `src` 写入单元格（与上式等价，仍须落在格内）。
5. 需要转换引用时用临时同步稿，**默认不把**飞书 token 写回正式 `prd.md`。
6. manifest 记录 folderToken 与图片 sha256→fileToken / block_id 映射；未变化则复用。
7. 飞书不能把 Drive `/file/` 页 URL、需 SSO 的 pages 链接当图片直链 `href`（易 302/鉴权失败）。

## Manifest

路径建议：`requirements/<目录>/prd-feishu-sync-manifest.json`

```json
{
  "schema_version": 1,
  "docUrl": "",
  "docToken": "",
  "strategy": "module-row",
  "assetFolder": { "name": "", "folderToken": null },
  "baseline": {
    "sourceCommit": null,
    "feishuRevision": null,
    "syncedAt": null,
    "stage": null
  },
  "units": {}
}
```

## 写后自检

**硬项（不通过则不得宣称同步成功）**

1. 全文**无**裸 `[PRD-SYNC:` 字符串。
2. 新写的正文没有文末「文档状态」。旧文档已有这块时，本次没有把它改成通过。
3. 章节符合 `references/v3-overrides.md`。没有埋点内容时，正文里没有「埋点需求」。不因为没有 `MODULE-N` 判失败。
4. `create`/`push` 使用了 **XML** 写入路径；文档已有内容时，command 清单中**不得**出现 `overwrite`。
5. 若本地/基线存在流程画板：飞书对应位置仍为 whiteboard（不得只剩文本箭头 `<pre>`）。
6. 若本次同步含示例图或表格配图：目标表格片段内 `<img>` 数量 = 预期；**同名图不得残留在表格外**（有则 `block_delete` 后复读）；仅表格外有图、格内无图 → **同步失败**。

**告警项（不阻断同步成功）**

- 数据表缺表头底色（对话 warning）。
- 文字墙不在 push 里下结论。审阅问题由 `prd-review` 写在需求目录。

## 意图路由

本文件只提供写入规程。入口以 `rules/product-routing.mdc` 和 `references/v3-overrides.md` 为准。

1. 还没有 feature list、用户说同步飞书：由 `prd-deliver` 按下面的 push 做块级写入。不记版本，不发群通知，不写文末「文档状态」，不标红。
2. 已有 feature list：不要把 `prd.md` 同步上去。改走 `prd-write` 直接改飞书。
3. 还没有 feature list、用户说同步回来：把飞书最新正文拉回覆盖 `prd.md`。不追加版本行。
4. `req-new` 创建空文档时走下面的 create。正文用 `req-new/references/templates.md` 的空骨架，不追加「文档状态」。

---

### create

1. 已有 `doc_token` → 停止。不要覆盖已有文档。用户要接管另一篇时先确认再换绑。
2. 标题用 `metadata.name`。name 里如果还套着 `【】` 或末尾 `PRD` / `prd`，先按 `req-new` Step 2 清洗并写回 `metadata.name`，不改已经建好的目录名。正文用 `req-new/references/templates.md` 的空骨架。不写文末「文档状态」，不标红。
3. **`lark-cli docs +create ... --as user --doc-format xml`**（禁止默认 markdown）。
4. 按「同一文档的 wiki 与 docx」解析刚创建的地址，再写回 `metadata.feishu.*`（含 `wiki_token`）与 `feishu_doc`。`last_synced_stage=skeleton`；`v9_synced=false`；`consistency.status=unknown`；初始化 manifest。把展示地址写到本地 `prd.md` 末尾的「飞书文档」。已有这一节就替换地址，没有就追加。不要把这一节写入飞书。
5. `+fetch` 回读。确认正文是版本变更记录、需求概述、需求详情，没有文末「文档状态」，没有裸 BEGIN/END。

### push

0. 只在还没有 feature list 时，由 `prd-deliver` 调用。已有清单时停止，改走 `prd-write`。
1. 出口门禁已通过才写入：法务非「需调整」、`review` 无未关闭 P0 且 `consistency=pass`、当前飞书 `revision_id` 等于 `metadata.review.feishu_revision`（有子文档时还核 `detail_feishu_revision`）。任一不满足 → STOP，整组重跑。不追问发布，不写版本行，不发群通知，不标红，不写文末「文档状态」。
2. `+fetch` 飞书（with-ids）；若仍有旧裸 marker → **先迁移**再改契约（迁移也用局部替换，禁止整篇 overwrite）。
3. 按章节标题算差异：资源、版本变更记录、需求概述、需求详情、埋点需求（有内容才有）。不按 MODULE 章节图。不改未变更的 whiteboard。不把校验行写成通过或失败。需求概述只按已确认的范围增量更新。若存在评审修改记录则按存量兼容删除。
4. 按块写入。需求详情里示例图所在的表格单元格用 `block_replace` 写入 `<img …/>`，禁止 `media-insert` 填进表格或 callout。不得清空需求概述。不得 `overwrite`。不写版本行，不写快照路径。飞书版本表若还有「对应 spec / demo」列，删掉该列表头和格子。本地 `prd.md` 的版本表只保留三列。比较正文时去掉已有的 `<span text-color="red">`。写回时不把红色 span 写回去，也不要新加红色。
5. 流程/Mermaid：按「画板保活」表执行；写入失败 → **STOP**（策略 A），不得文本顶替后继续。
6. 任 unit 定位失败 / revision 冲突 → **立即 STOP**，询问用户。文档已有内容时不得整篇覆盖。
7. 记录 `feishu_revision`。不要新增或重置文末「文档状态」。不要把机器区插进文末。
8. 回读 + 写后自检（含 command 清单，以及图示位置）；更新 `last_synced_*`、`feishu_revision`、manifest；`last_synced_stage=current`。不因本次 push 把 `v9_synced` 设为 true，也不写 `prd.baseline`。  
   不得把校验行写成已通过。push 成功后清空或标注失效 `metadata.review.feishu_revision` 与 `detail_feishu_revision`（飞书已变，记版本前须重审）。

### pull / reconcile

飞书 → 本地的正路，只用于拉回。用户只贴飞书链接、说「同步回来 / 按飞书改本地」且未点名本命令时，也按本节执行，不要整篇覆盖 `prd.md`。绑定文档上的新决定不走本节。

1. **Read** `three-way-sync.md`，并按其中「飞书先改、贴回工作区」执行。
2. 用绑定 `doc_token` 做 `docs +fetch`（契约区与可选评论）。聊天粘贴的正文只当线索，不能代替 fetch。评审修改记录不作为契约。
3. 同时读本地 `prd.md`、原型（`prototypes/` / `assets/`，没有则记缺失），以及上次 baseline/manifest。形成决策项（`ED`/`CM`/`FB`），并写明是否还要改原型。
4. **STOP**；用户确认接受项后，只写入同意的本地章节或原型。禁止用本地旧稿再 `push` 盖掉本次飞书手改。写回版本表时不追加版本行。本地版本表只保留三列。写回 `prd.md` 时去掉 `<span text-color="red">` 和对应 `</span>`，不把颜色留在本地。
5. 更新 metadata：`last_synced_*`、`feishu_revision`。不追加版本行，不写快照，不发群通知，不改文末「文档状态」。
6. 写完停住。不记版本，不发群通知。不要把拉回说成已经同步回飞书。

### status

打印绑定、`v9_synced`、`last_synced_*`、只读 `consistency`、契约漂移一句话。不写远端。

### rebind

展示旧/新目标 → **STOP 确认** → 按「同一文档的 wiki 与 docx」解析新地址并更新绑定（`doc_token`、`wiki_token`、展示用 `doc_url` / `feishu_doc`）。换绑后停住。不要把换绑说成记入版本，也不要补文末「文档状态」。

## 与工作区技能协作

`req-new` 调用 create。`prd-deliver` 在还没有 feature list 时调用 push。`prd-write` 在已有 feature list 后按块改飞书。版本行和群通知只属于 `prd-feature-list`。

## 输出

目标文档、是否真实写入、是否 XML、实际 command 清单、改了哪些块、是否触碰画板、写后自检、失败项。不要把这次同步说成已经记入版本。  
若因策略 A 停下：明确写出卡住的 unit、原因、请用户选「重试局部 / 指定 block」。文档已有内容时不提供整篇覆盖。
