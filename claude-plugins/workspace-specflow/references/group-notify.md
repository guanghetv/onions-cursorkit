# 群通知

只由 `prd-feature-list` 在清单、飞书快照和版本行都写完之后调用。`prd-deliver` 不发。第一版 feature list 就是版本 1，也发。之后每一版再发一次。

找到群之后不在本机发信，改为 POST Multica Autopilot「需求更新通知」的 webhook，由葱明发送。不走 `notify_spec_published`，不走 `multica-feishu-collab-notify`，不写 Issue 评论。

禁止：

- `lark-cli im +messages-send`（含 `--as user`、`--as bot`，以及省略 `--as`）
- `--profile congming-multica` 或任何本机 bot profile 发这封通知
- webhook 失败后改用当前用户重发
- `meegle workitem update` 去建群，包括 `group_type=auto`
- `lark-cli im +chat-create`、`+chat-search`、`+chat-list` 代替项目卡上的群
- 把葱明-multica 或默认飞书 CLI 拉进群
- 在结果里打印 webhook URL 或 token
- 消息里写变更全文、测试 spec 链接

通知失败不删除 `spec/vN/feature-list.md`、`spec/vN/feishu-snapshot.md` 和版本表这一行，也不恢复 `prd.md`。

## 1. 找到项目卡

展示地址是 `metadata.feishu.doc_url`。正文 token 是 `doc_token`。知识库节点是 `wiki_token`，没有则为空。群消息里的 `doc_url` 用展示地址。

用户本轮给了 `project.feishu.cn` 工作项链接，或 metadata 里已有工作项 ID：只读这一张卡。没有链接、也没有已保存的工作项 ID 时，`project_key` 用 `ruxiao`。wiki 地址解析失败，或鉴权、网络失败：跳过发消息，写明原因。

1. `meegle project search --project-key <project_key>` 确认空间可用。不可用则跳过发消息。
2. `meegle workitem meta-types --project-key <project_key> --format json`，取显示名为「迭代需求」的 `type_key`。列表里没有这个显示名：跳过发消息，不要改用 `tec_prd`。
3. 用这个 `type_key` 调 `meegle workitem meta-fields`，确认「需求文档」的 `field_key`。以当次显示名为准。
4. 有 `wiki_token` 时两个 token 都匹配。没有时只匹配 `doc_token`。

0 张：跳过，结果写「未找到项目卡」。命中之后对每一张卡读群。

## 2. 读取需求群

对每一张命中的卡：

```bash
meegle workitem get --work-item-id <id> --project-key <project_key> \
  --fields '["group_type"]' --format json
```

从 `work_item_fields` 里 `key=group_type` 的 `value.group_id` 取值。只有 `oc_` 前缀才算有群。同一个 `chat_id` 只保留一次。不要补建群。

恰好 1 个群：直接 POST。多于 1 个：只向产品展示项目卡名称。产品可以多选有群的卡。不选或取消：跳过发通知，版本记录仍有效。可发送的群是 0 个：结果写「项目卡还没有需求群」。

## 3. 调用需求更新通知 webhook

每个要发的 `chat_id` 单独 POST 一次，不要改地址：

`https://multica.yc345.tv/api/webhooks/autopilots/awt_2iYIQNOIX7Ekg5-cqvFjHoYZ7lKKsC4TJRr8owW5WmU`

`publish_version` 用 feature list 的版本号。`change_summary` 用版本表这一行的更新内容。`baseline_revision_id` 用这次快照的 `feishu_revision`。

```bash
curl -sS -X POST "https://multica.yc345.tv/api/webhooks/autopilots/awt_2iYIQNOIX7Ekg5-cqvFjHoYZ7lKKsC4TJRr8owW5WmU" \
  -H "Content-Type: application/json" \
  -d '{"chat_id":"<oc_...>","doc_url":"<feishu.doc_url>","change_summary":"<版本表更新内容>","publish_version":"<feature list 版本号>","baseline_revision_id":"<feishu_revision>"}'
```

HTTP 2xx：结果写「已提交需求更新通知，由葱明发群」。非 2xx 或网络失败：版本记录仍有效，结果写明状态码或失败原因。不要改用本机 `im +messages-send` 重发。
