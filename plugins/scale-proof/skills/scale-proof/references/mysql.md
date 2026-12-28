# MySQL · InnoDB 并发与复制

按实际引擎、隔离级别、会话变量和执行计划复核。用两个独立连接控制事务边界，保留锁等待图与业务流水。

## 事务语义

[innodb-transaction-model](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-model.html) · [innodb-locks-set](https://dev.mysql.com/doc/refman/8.4/en/innodb-locks-set.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
MY-01 | 库存丢更新 | 读余量后按旧值覆盖 | 两会话同时扣最后一件 | 成功行数等于库存差
MY-02 | 条件更新无效 | UPDATE WHERE balance >= amount 的返回处理 | 余额恰好足够与不足各试一次 | 零行不记成功流水
MY-03 | 先查后建竞态 | 业务键唯一索引与重复键处理 | 同时创建同一订单 | 仅一条，重试返回同一结果
MY-04 | 可空唯一键 | SHOW CREATE TABLE 与 NULL 语义 | 同租户两次缺省外部编号 | 满足业务去重范围
MY-05 | 写偏斜 | 跨行总额限制与快照读取 | 并发改不同记录突破总额 | 跨行约束仍成立
MY-06 | 快照读混用当前读 | 普通 SELECT 与 FOR UPDATE | 两读之间提交竞争事务 | 决策使用约定版本
MY-07 | 锁定读脱离事务 | autocommit、连接标识 | 锁定读后暂停再发写 | 保护持续到最后一次受保护写
MY-08 | 批量写部分成功 | 异常捕获与回滚范围 | 第 N 行触发唯一冲突 | 整批约定与落库一致

## 锁与执行计划

[innodb-locks-set](https://dev.mysql.com/doc/refman/8.4/en/innodb-locks-set.html) · [innodb-deadlocks](https://dev.mysql.com/doc/refman/8.4/en/innodb-deadlocks.html) · [explain](https://dev.mysql.com/doc/refman/8.4/en/explain.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
MY-09 | 反向获取行锁 | 死锁报告、业务锁顺序 | A→B 与 B→A 转账 | 牺牲事务完整回滚，重试不重扣
MY-10 | 锁等待超时 | innodb_rollback_on_timeout 与上层提交 | 第二条语句被阻塞至超时 | 第一条不被误提交
MY-11 | 范围锁阻塞插入 | 隔离级别、索引边界、data_locks | 区间内外分别插入 | 锁范围有解释，等待在预算内
MY-12 | 索引失配扩大锁面 | 实际扫描行数与谓词类型 | 大表上按不同绑定类型更新 | 无无关租户大面积阻塞
MY-13 | 跳锁任务饥饿 | SKIP LOCKED 与重扫机制 | 长期锁住最老任务后释放 | 其他任务推进，老任务最终领取
MY-14 | 外键联动 | 父子表约束和删除计划 | 删除父行时并发插入子行 | 无孤儿，冲突可识别
MY-15 | 长快照拖住清理 | 活跃事务年龄、历史链长度 | 慢导出并发更新后结束快照 | 历史链回落且磁盘可控
MY-16 | 元数据锁排队 | DDL、metadata_locks | 隔离长事务期间排入变更和查询 | 超时可撤，队列能排空
MY-17 | 深分页漂移 | 排序字段、唯一次序、扫描量 | 翻页间插入同排序值行 | 按约定快照无漏重，末页耗时可控

## 连接、持久性与副本

[innodb-transaction-model](https://dev.mysql.com/doc/refman/8.4/en/innodb-transaction-model.html) · [replication](https://dev.mysql.com/doc/refman/8.4/en/replication.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
MY-18 | 连接池污染 | 隔离级别与 session 变量重置 | 事务异常后下一个租户复借 | 无残留事务或上下文
MY-19 | 池内嵌套借用 | 外层事务占有连接再开新事务 | 并发达池上限 | 无永久互等，超时后归还
MY-20 | 提交结果未知 | COMMIT 回包丢失处理 | 提交后断开再查业务键 | 能对账且不会重写
MY-21 | 读写分离延迟 | 路由、GTID 与等待上限 | 暂停测试复制后立刻读 | 强读可见或明确超时
MY-22 | 副本应用停滞 | 复制工作线程状态与错误 | 制造隔离数据冲突后恢复 | 告警、追平并核对行值
MY-23 | 切换后双写 | 写入口和旧主隔离策略 | 主从切换时保留旧连接 | 旧主不再接受有效业务写
MY-24 | 崩溃持久性 | 刷盘、binlog 与确认策略 | 可丢弃实例重启后对账 | 已确认流水损失不超过约定 RPO

## 复验示例

复验 MY-10 时连接 A 锁住第二行，连接 B 在同一事务先改第一行再改第二行。等待超时后走实际异常处理，第三个连接读取两行和业务流水。死锁牺牲事务与普通锁超时的回滚范围要分开核对。解除 A 后再重试同一业务键，检查是否重复执行第一步。

[innodb-error-handling](https://dev.mysql.com/doc/refman/8.4/en/innodb-error-handling.html) · [metadata-locking](https://dev.mysql.com/doc/refman/8.4/en/metadata-locking.html)

## 边界与恢复复验

[replication-howto](https://dev.mysql.com/doc/refman/8.4/en/replication-howto.html) · [replication-gtids](https://dev.mysql.com/doc/refman/8.4/en/replication-gtids.html) · [windows-install-archive](https://dev.mysql.com/doc/refman/8.4/en/windows-install-archive.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
MY-25 | GTID 等待结果误读 | 提交后捕获的 GTID 集与副本执行集 | 停止 SQL 应用后调用 WAIT_FOR_EXECUTED_GTID_SET，再恢复 | 仅返回 0 且实际数据可见时宣布追平
MY-26 | 复制线程假健康 | SHOW REPLICA STATUS 的 IO 与 SQL 状态和最后错误 | 分别中止接收及应用线程 | 能区分接收中断与应用滞后
MY-27 | 复制过滤遗漏 | 按库表过滤规则和跨库事务 | 单事务改两库并比较源、从行数 | GTID 追平后仍按业务表核对，无静默缺行
MY-28 | 克隆实例身份碰撞 | server_id、server_uuid 与实例目录 | 从备份恢复的新节点注册前比对 | 复制参与者身份唯一，未复用源数据目录
MY-29 | 并行提交可见性 | 并行 worker、提交顺序和事务依赖 | 一个慢事务与无关短事务并发提交 | 不能以单个后到标记代替所需事务集合的完成
