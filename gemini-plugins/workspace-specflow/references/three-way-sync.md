# 三端对齐

已有 feature list 的需求以当前飞书文档为底稿，不再把飞书转成 `prd.md` 再同步回去。阶段规则见 `references/v3-overrides.md`。下面只用于还没有 feature list、本地仍有 `prd.md` 的需求，以及没有 `spec_version` 的旧需求。

原型、飞书需求文档、`prd.md` 在这一阶段是同一需求的三份载体。

## 主路径

还没有 feature list 时，先确认范围和原型，再由 `prd-write` 只写本地 `prd.md`。飞书手改先拉回覆盖 `prd.md`，再由 `prd-deliver` 按块写回。这一步不记版本，不发群通知。不要整篇覆盖飞书。

## 任一端先改

写入另外两端之前：

1. 读出三端当前内容。飞书用 `lark-cli docs +fetch`，需求概述、需求详情和埋点需求（若有）都要整段读完。工具截断时按块继续取。只拿到开头和结尾，视为没读完，不得比较。`revision_id` 跳号只说明文档被写过，不能当成插入了图片。没有的一端记为缺失。本地 `prd.md` 末尾的「飞书文档」只留展示地址，不参与比较，也不写入飞书。版本表只保留三列，不保留「对应 spec / demo」。`/wiki/<node_token>` 与 `/docx/<obj_token>` 由 `wiki +node-get` 解开后 `obj_token` 相同，就是同一份文档。
2. 用一段判断说明差异：哪一端更新、影响哪些模块、建议如何写回另外两端。
3. 用户明确确认前，不写另外两端。
4. 确认后只改用户同意的那一端或两端。飞书文档已有内容时禁止整篇覆盖。

## 何时提示、何时写回

`prd-write` 或 `prd-deliver` 开始前做上面的差异提示。用户这一轮只确认改 `prd.md` 或只改原型时，不写另外一端。

用户说「同步飞书」「写到飞书」时，还没有 feature list 才由 `prd-deliver` 按块写入。这一步不记版本，不发群通知。已有 feature list 时停，改走 `prd-write` 直接改飞书。

## 绑定文档上的新决定

链接先按「同一文档的 wiki 与 docx」解开。得到的 `obj_token` 等于某个需求的 `doc_token`，或 `node_token` 等于该需求的 `wiki_token`，或等于该需求展示地址里的 token，就是这篇绑定文档。不要只拿 URL path 最后一段去比对。

| 用户在说什么 | 走哪条 |
|---|---|
| 同步回来、按飞书改本地、飞书里我已经改过了 | 还没有 feature list 时走下一节，用飞书最新正文覆盖 `prd.md`。已有 feature list 时不再覆盖成 `prd.md` |
| 更新需求、改范围、这条先不做了，并带上这篇绑定文档 | 新的产品决定。还没有 feature list 时写入 `prd.md`。已有 feature list 时由 `prd-write` 按块改飞书 |

`/fs-doc` 只处理排版和措辞。token 已经绑在某个需求上时，不用它改需求正文。版本行只在 `prd-feature-list` 完成时追加。

## 飞书先改、贴回工作区

只用于还没有 feature list、本地仍有 `prd.md` 的需求。产品先在飞书里改了文档，再把链接或正文贴进会话，要求更新本地时：

1. 用绑定文档的 `doc_token` 做 `lark-cli docs +fetch`。聊天粘贴的正文只当线索，不能代替 fetch。
2. 同时读 `prd.md` 和原型，展示差异。
3. 用户确认前，不改 `prd.md`，不改原型，也不用本地旧稿覆盖飞书手改。
4. 确认后用飞书最新正文覆盖 `prd.md`。不追加版本行，不写快照，不发群通知，不写文末「文档状态」，不标红。

用户没说命令名、只贴了链接要求同步回来时，同样按本条执行。用户是在绑定文档上给出新的产品决定时，不走本条。

## 草稿超前，还是另一端多了内容

不要用 `feishu.last_synced_at` 单独判断手改。还没有 feature list 时，本地 `prd.md` 本来就可以新于飞书。

飞书没有当前 `prd.md` 里没有的规则，原型也没有当前 `prd.md` 里没有的流程时，本地只是还没同步。`prd-write` 可以继续改 `prd.md`。`prd-deliver` 再按块写入飞书。

飞书或原型有一句当前 `prd.md` 没有的规则，或飞书正文没读完：先并列引用两边原句，等产品确认后再写。不能用本地旧稿把飞书手改盖掉。

## 旧需求与测试技能

没有 `spec_version` 的旧需求继续读 `prd.md` 和 `test/test-spec.md`。已有 `spec/vN` 时，产品正文读飞书文档和 `spec/vN/feishu-snapshot.md`，需求目录里不再有 `prd.md`。

`qa-spec`、`qa-sync-xmind`、`qa-execute` 的读取和生成规则以这三个技能原文为准，本文件不改它们。
