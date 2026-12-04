---
name: database-mongo
description: "MongoDB 使用规范（待团队补充）. Prefer when working on files matching: **/*.go"
---

# MongoDB 使用规范

## 参考

请参考以下通用 MongoDB 最佳实践：

- 合理设计索引，避免全集合扫描
- 避免存储超大文档（单文档 < 16MB BSON 限制，实际应远小于此值）
- 连接使用连接池，不得每次操作新建连接
- 写操作使用合适的 WriteConcern 保证数据安全
