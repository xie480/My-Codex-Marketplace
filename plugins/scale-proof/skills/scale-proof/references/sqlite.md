# SQLite

区分普通文件、WAL 与私有内存库，先用两个真实连接确认指向同一文件。

## 检查与复验

[isolation.html](https://sqlite.org/isolation.html) · [wal.html](https://sqlite.org/wal.html) · [lang_transaction.html](https://sqlite.org/lang_transaction.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
SQ-01 | 抢写升级 | BEGIN DEFERRED 与首次读 | 两连接先读再同时写 | 失败方回滚重读后提交 | 延长 busy_timeout 不一定解开升级僵局
SQ-02 | 旧快照晋升 | WAL 的 SQLITE_BUSY_SNAPSHOT | A 读后 B 提交再让 A 写 | 重新开始事务并重算 | 仅重试最后一条 SQL 仍基于旧值
SQ-03 | 检查点饥饿 | wal_checkpoint 返回帧数与游标寿命 | 长读期间反复写再关闭游标 | 阻塞解除后检查点推进 | WAL 文件未缩小不等于未复用
SQ-04 | 跨连接事务错位 | 池借还记录与连接标识 | BEGIN 后让异步步骤换连接 | 回滚覆盖预期写集 | 同一文件不代表同一事务
SQ-05 | 内存测试假通过 | 连接串与 schema_version | 两个连接交叉读写标记行 | 竞争者确实看到同一数据 | 独立 :memory: 库没有真实锁竞争
SQ-06 | 提交遇忙 | 回滚日志模式下读锁和 COMMIT 返回码 | 持读锁至首次提交失败再释放 | 核对事务仍活跃时只重试提交 | 重放扣款可能重复

## 并发边界与故障恢复

SQLite 3，记录 sqlite_version()、编译选项与每个连接的 PRAGMA。WAL 仅在支持共享内存的本机文件系统验证。

[pragma.html](https://sqlite.org/pragma.html) · [foreignkeys.html](https://sqlite.org/foreignkeys.html) · [eqp.html](https://sqlite.org/eqp.html) · [isolation.html](https://sqlite.org/isolation.html) · [wal.html](https://sqlite.org/wal.html) · [lang_transaction.html](https://sqlite.org/lang_transaction.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
SQ-07 | 连接外键开关不一致 | 逐连接 foreign_keys 与 foreign_key_check | 池轮换后尝试写入无父行的子项 | 要求约束的连接均拒绝并可回滚 | 事务中更改开关可能无效
SQ-08 | 级联删除占写锁 | 子表外键列索引与查询计划 | 扩大子表后删除父行并发另一写者 | 分开量化定位与级联写成本 | 父键有索引不能替代子表查找
SQ-09 | 延迟约束提交失败 | DEFERRABLE、COMMIT 错误与事务状态 | 先插子行再分别补齐或遗漏父行 | 失败时修复或回滚后才归还连接 | 语句成功不等于提交成功
SQ-10 | 排序临时树溢出 | EXPLAIN QUERY PLAN 的 USE TEMP B-TREE | 增加结果宽度并比较匹配排序的联合索引 | 同序结果下记录临时空间和读锁时长 | 小结果集排序未必值得新索引
SQ-11 | 自动检查点尾刺 | wal_autocheckpoint、WAL 帧与逐次提交耗时 | 跨越配置页数并对比空闲时主动检查点 | 量化触发提交的 P99 和空闲恢复 | 平均写速会掩盖周期峰
SQ-12 | 耐久级别混测 | journal_mode 与 synchronous 的实取值 | 同批量分别测试 FULL 和 NORMAL | 分别记录同步开销与允许丢失边界 | 正常重开无法证明断电安全
