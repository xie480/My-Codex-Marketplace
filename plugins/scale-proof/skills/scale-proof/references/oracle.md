# Oracle Database

## 检查与复验

Oracle Database 19c 单实例为基准。先记录隔离级别、UNDO 策略与执行计划。RAC、并行查询或受许可限制的诊断工具须另核适用条件。

[data-concurrency-and-consistency.html](https://docs.oracle.com/en/database/oracle/oracle-database/19/cncpt/data-concurrency-and-consistency.html) · [SELECT.html](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/SELECT.html) · [CREATE-SEQUENCE.html](https://docs.oracle.com/en/database/oracle/oracle-database/19/sqlrf/CREATE-SEQUENCE.html) · [tuning-database-buffer-cache.html](https://docs.oracle.com/en/database/oracle/oracle-database/19/tgdba/tuning-database-buffer-cache.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
ORA-01 | 逐语句快照漂移 | READ COMMITTED、两次 SELECT 和提交顺序 | 读订单后并发提交明细再读总额 | 要求一致报表时核对同一视图 | 单条语句读一致不覆盖多条查询
ORA-02 | 串行化冲突 | SERIALIZABLE 与 ORA-08177 | 建立快照后让另一会话提交同一行修改 | 失败事务从新快照重新判定业务条件 | 原事务内盲重试仍可能冲突
ORA-03 | 等待锁超出预算 | FOR UPDATE NOWAIT 或 WAIT 与阻塞会话 | 长持一行，分别立即领取及限时领取 | 超时路径释放此前持有的资源 | 客户端超时不证明服务端已回滚
ORA-04 | 跳锁任务饥饿 | SKIP LOCKED 与最老待领时间 | 锁定最早任务，其他消费者连续领取后解锁 | 旧任务最终得到处理且无重复所有者 | 一次空结果不代表队列空
ORA-05 | 锁顺序环路 | ORA-00060、事务内前序 DML 与键序 | 两会话反序更新两行 | 明确整笔回滚边界后重试并对账 | 死锁语句回滚不保证撤销此前写入
ORA-06 | 无索引外键阻塞 | 子表 FK 索引前导列与 TM 等待 | 父键删除期间并发修改无关子行 | 对比加匹配索引前后的阻塞范围 | 仅更新父表普通列不能复现
ORA-07 | 长读历史版本不足 | ORA-01555、查询时长和 UNDO 空间 | 有限测试表空间中持续更新长扫涉及的块 | 记录可维持的读窗口和失败恢复 | UNDO_RETENTION 非无条件保证
ORA-08 | 序列回滚空洞 | NEXTVAL、CACHE 与唯一约束 | 并发取号后回滚部分事务 | 已提交键唯一，连续账务编号另审 | 序列缺号不等于丢订单
ORA-09 | 序列顺序误用 | ORDER 设置及提交时间线 | 先取号的会话最后提交，按高水位增量扫描 | 晚提交低号记录可补读 | 取号有序不保证提交有序
ORA-10 | 热点块事务槽争用 | enq: TX - allocate ITL entry 与段 INITRANS | 多会话更新同块不同键再分散块 | 等待随块分散而变化才定位槽争用 | 同一行排队先查行锁
ORA-11 | 游标占用锁过久 | 显式 FOR UPDATE 与提交位置 | 读取一行关闭游标后从另一会话更新 | 核对锁在事务结束后释放 | 关闭游标不能替代提交
ORA-12 | 先查后建重复 | 唯一键、ORA-00001 和请求标识 | 两个会话均查空后插入同键，分别提交及回滚首笔 | 并发方复查已存内容与原请求一致 | 唯一冲突也可能来自不同业务请求
