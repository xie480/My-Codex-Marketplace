# MongoDB

副本集或分片事务先核对驱动、FCV 与 writeConcern，单文档路径不要求多文档事务。

## 检查与复验

[write-operations-atomicity](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/) · [transactions-in-applications](https://www.mongodb.com/docs/manual/core/transactions-in-applications/) · [retryable-writes](https://www.mongodb.com/docs/manual/core/retryable-writes/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
MG-01 | 余额覆盖 | updateOne 的过滤条件与 matchedCount | 两客户端读同一版本再扣减 | 成功数与变化量相符 | 单次写原子不保护此前的读
MG-02 | 数组重复追加 | 事件键和 $push 更新路径 | 同事件并发提交两次 | 按业务键只保留一次 | 允许重复的审计轨迹另计
MG-03 | 批量部分成功 | ordered 与 writeErrors 索引 | 中间插入重复键再重试 | 只补未完成项 | 无序批次不能按首错截断
MG-04 | 提交结果未知 | UnknownTransactionCommitResult 标签 | 隔离注入提交回复丢失 | 核对事务结果再决定重试 | 不能一律重跑业务回调
MG-05 | 事务体重入 | withTransaction 内外部调用 | 制造瞬态写冲突 | 重复回调不重复通知 | 事务外服务不会随库回滚
MG-06 | 副本读取倒退 | session 与读写关注级别 | 写后在落后副本读取 | 满足已承诺的因果路径 | 独立会话不自动共享因果链

## 并发边界与故障恢复

MongoDB 6–8，池事件以 Node 驱动 6.x 为例。按成员拆分连接和复制指标，记录拓扑、选举与请求时间线。

[connection-pools](https://www.mongodb.com/docs/drivers/node/current/connect/connection-options/connection-pools/) · [transactions-production-consideration](https://www.mongodb.com/docs/manual/core/transactions-production-consideration/) · [sharding-choose-a-shard-key](https://www.mongodb.com/docs/manual/core/sharding-choose-a-shard-key/) · [explain-results](https://www.mongodb.com/docs/manual/reference/explain-results/) · [read-isolation-consistency-recency](https://www.mongodb.com/docs/manual/core/read-isolation-consistency-recency/) · [cursors](https://www.mongodb.com/docs/manual/core/cursors/) · [write-operations-atomicity](https://www.mongodb.com/docs/manual/core/write-operations-atomicity/) · [transactions-in-applications](https://www.mongodb.com/docs/manual/core/transactions-in-applications/) · [retryable-writes](https://www.mongodb.com/docs/manual/core/retryable-writes/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
MG-07 | 突增时等连接 | checkoutStarted/Failed、maxPoolSize 与 waitQueueTimeoutMS | 固定池上限，占满后再发短查询 | 等待有界，归还后队列排空 | 服务端执行快仍可能在客户端排队
MG-08 | 冷启动建连串行 | 每进程 MongoClient 数、maxConnecting 及 ready 事件 | 同负载比较预热和新建客户端 | 区分握手与命令耗时，连接总数在预算内 | 监控连接另计
MG-09 | 选举后已确认写消失 | w、journal 和多数提交点 | 隔离副本集比较 w:1 与 majority 确认后切主 | 按声明的持久性对账已确认键 | wtimeout 不能证明写入未发生
MG-10 | 报表跨页混读 | readConcern、会话与翻页排序键 | 两页之间更新排序字段并插入记录 | 要求固定视图时核对同一快照的全集 | majority 并不冻结后续独立查询
MG-11 | 深分页扫描放大 | executionStats 的 totalKeysExamined、totalDocsExamined 与 nReturned | 对照首尾页和带唯一尾键的范围翻页 | 相同结果下扫描量及 P99 受控 | 小表 COLLSCAN 可能合理
MG-12 | 递增片键集中写入 | 各片写速率、chunk 范围和片键频率 | 分别灌入递增与分散的合成键 | 最忙片吞吐和迁移开销符合预算 | 均匀存量无法证明增量均匀
MG-13 | 查询广播拖尾 | mongos explain 命中分片与合并时长 | 对照带片键前缀和跨租户筛选并延迟一片 | 确认慢片对整批尾延迟的贡献 | 全局汇总可接受多片
MG-14 | 副本积压越过容忍窗口 | 成员 applied optime、读偏好和路由目标 | 限速一副本再恢复，周期读取版本标记 | 计算最大陈旧时间和追平耗时 | 无写时仅看最后写入时间会误报
MG-15 | 长事务抢占缓存 | 事务年龄、WiredTiger 脏页与 abort 标签 | 固定写速逐步延长事务并扩大写集 | 超限能退出且未留下部分业务结果 | 6.2 起 TransactionTooLargeForCache 不应指望服务端自动重试
MG-16 | 慢消费遗留游标 | getMore、open cursors 和 close 路径 | 读取一批后取消半数请求并等待回收 | 活跃游标回落且取消后停止拉取 | 常驻 change stream 单列
