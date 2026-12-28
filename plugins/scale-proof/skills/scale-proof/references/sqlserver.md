# SQL Server

核对 SQL Server 数据库兼容级别、RCSI 和 SNAPSHOT 开关，Azure 默认行为单独查。

## 检查与复验

[sql-server-transaction-locking-and-row-versioning-guide](https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-transaction-locking-and-row-versioning-guide) · [hints-transact-sql-table](https://learn.microsoft.com/en-us/sql/t-sql/queries/hints-transact-sql-table)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
MSQ-01 | 脏读掩盖阻塞 | NOLOCK 查询与未提交行 | 读后让写事务回滚 | 对账查询不采信回滚值 | 报表允许近似时按约定判断
MSQ-02 | 版本读漂移 | READ_COMMITTED_SNAPSHOT 与事务边界 | 两条查询间插入提交 | 跨语句不变量仍成立 | 语句快照并非事务快照
MSQ-03 | 快照更新冲突 | 错误 3960 与事务重试处 | 双快照写同一行 | 失败事务整体重新计算 | 不能沿用旧实体覆盖
MSQ-04 | 领取任务跳锁 | READPAST 与锁粒度 | 分别持行锁和页锁取队首 | 跳锁和等待按期限处理 | READPAST 不跳过页锁
MSQ-05 | 批量锁升级 | 锁升级事件与索引范围 | 大批更新并测无关键查询 | 无超预算阻塞并可回滚 | ROWLOCK 不能保证永不升级
MSQ-06 | 死锁牺牲者 | 1205 与死锁图的资源顺序 | 双连接反序写两表 | 牺牲者重试后终态一致 | 普通超时不能直接归为死锁

## 并发边界与故障恢复

SQL Server 2016+ 可查 Query Store，等待统计从 2017 起可用。内存授权反馈须先核实版本、兼容级别与执行模式。

[intelligent-query-processing-memory-grant-feedback](https://learn.microsoft.com/en-us/sql/relational-databases/performance/intelligent-query-processing-memory-grant-feedback) · [monitoring-performance-by-using-the-query-store](https://learn.microsoft.com/en-us/sql/relational-databases/performance/monitoring-performance-by-using-the-query-store) · [sql-server-transaction-locking-and-row-versioning-guide](https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-transaction-locking-and-row-versioning-guide) · [hints-transact-sql-table](https://learn.microsoft.com/en-us/sql/t-sql/queries/hints-transact-sql-table)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
MSQ-07 | 参数倾斜计划退化 | Query Store 的 plan_id、执行次数及逻辑读 | 选择高低频租户交替首编译 | 分别评估两类参数的读量与 P99 | 不同计划本身不构成回退
MSQ-08 | 过量内存授权排队 | RESOURCE_SEMAPHORE 与 requested/granted/used memory | 并发宽排序，比较单次和多次执行 | 量化授权等待与实际峰值差距 | 首次执行不能证明反馈生效
MSQ-09 | 低估导致溢写 | 实际计划 spill 警告与 tempdb 用量 | 保持并发扩大哈希输入偏差 | 定位落盘算子与尾延迟同步变化 | 临时表自身占用另算
MSQ-10 | 长快照阻碍回收 | 最老快照事务、版本库页数与 ADR 配置 | 保留读快照并反复更新后释放 | 测版本空间峰值及清理滞后 | 启用 ADR 时需查用户库持久版本库
MSQ-11 | 范围保护扩大阻塞 | SERIALIZABLE 下 Range 锁和实际访问索引 | 空区间读后分别在区间内外插入 | 区间内符合隔离要求，量化区间外阻塞 | 缺索引时锁范围可能更大
MSQ-12 | 超时后事务遗留 | SET LOCK_TIMEOUT、@@TRANCOUNT 和 XACT_STATE() | 首条写成功后让第二条等锁超时 | 检查调用方清理后下一借用者无旧事务 | 锁超时不保证整笔自动回滚
