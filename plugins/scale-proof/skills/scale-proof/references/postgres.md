# PostgreSQL · MVCC、锁与恢复

核对服务端版本、事务快照、主备角色与 WAL 保留。记录 pg_stat_activity、pg_locks 和脱敏事务时间线，避免在生产执行破坏性复验。

## 可见性与事务

[transaction-iso](https://www.postgresql.org/docs/current/transaction-iso.html) · [explicit-locking](https://www.postgresql.org/docs/current/explicit-locking.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
PG-01 | 语句快照变化 | READ COMMITTED 多次查询 | 两次 SELECT 间提交并发更新 | 跨查询一致性满足业务要求
PG-02 | 可重复读提交冲突 | 隔离级别与 SQLSTATE 40001 | 两个旧快照更新同一行 | 以新事务重读，副作用不重复
PG-03 | 可串行化写偏斜 | 跨行谓词与 SSI 失败路径 | 两个会话分别撤掉最后值班者 | 一个事务被拒或约束仍满足
PG-04 | 冲突插入不可见 | ON CONFLICT DO NOTHING RETURNING | 并发提交相同唯一键 | 空结果不会被当作新建成功
PG-05 | 序列空洞 | nextval 与事务回滚 | 分配编号后回滚 | 业务不把缺号直接当作丢单
PG-06 | 长事务时间戳 | now 与 clock_timestamp 用途 | 事务中等待超过租期 | 过期判定使用约定时钟
PG-07 | 只读快照延迟 | SERIALIZABLE READ ONLY DEFERRABLE | 活跃写入时请求报表 | 区分快照等待与查询耗时

## 冲突与排队

[explicit-locking](https://www.postgresql.org/docs/current/explicit-locking.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
PG-08 | 外键与更新锁 | FOR UPDATE 与 NO KEY UPDATE | 非键更新期间插入引用行 | 阻塞范围能由实际锁模式解释
PG-09 | 咨询锁泄漏 | session 与 xact 级 advisory lock | 异常后复用同一连接 | 会话不保留上一请求的锁
PG-10 | 锁升级死锁 | 两个会话先共享再排他 | 同步进入升级点 | 40P01 被识别并有界重试
PG-11 | 事务错误未回滚 | 异常分支与连接复用 | 故意触发约束错误后继续查询 | 失败事务被回滚，连接可复用
PG-12 | 任务并发领取 | SKIP LOCKED 与状态写回 | 跳过被锁任务后释放 | 领取唯一，饥饿任务有回收
PG-13 | DDL 排队放大 | AccessExclusiveLock 与等待链 | 长读、变更与后续短读交错 | 取消变更后等待解除

## 清理与副本

[routine-vacuuming](https://www.postgresql.org/docs/current/routine-vacuuming.html) · [warm-standby](https://www.postgresql.org/docs/current/warm-standby.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
PG-14 | 清理受阻 | backend_xmin 与死元组数量 | 长快照期间反复更新 | 快照结束后清理能追上
PG-15 | 冻结压力 | relfrozenxid 年龄与自动清理 | 比较高更新表历史采样 | 冻结有进度，阈值前可干预
PG-16 | 表膨胀误判 | 可复用空间与物理文件大小 | 常规 VACUUM 后再插入 | 以复用和扫描成本判定
PG-17 | 复制槽积压 | restart_lsn 与 WAL 目录增长 | 暂停隔离订阅后恢复 | 槽位推进，磁盘占用可回落
PG-18 | 热备查询冲突 | pg_stat_database_conflicts | 长读与主库清理重叠 | 冲突取消可重试或延迟有界
PG-19 | 读己之写 | 提交 WAL 位置与回放位置 | 副本延迟时立即访问 | 追平后再读或路由主库
PG-20 | 同步提交等待 | 同步副本数与提交阶段 | 测试副本短暂不可达 | 等待有边界，未知结果可对账
