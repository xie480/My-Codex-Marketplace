# ClickHouse

区分引擎、分区键、异步插入确认点，核对部署版本和去重设置。

## 检查与复验

[replacingmergetree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) · [asynchronous-inserts](https://clickhouse.com/docs/optimize/asynchronous-inserts) · [deduplicating-inserts-on-retries](https://clickhouse.com/docs/guides/developer/deduplicating-inserts-on-retries)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
CH-01 | 替换键定义错 | ReplacingMergeTree 的 ORDER BY 与版本列 | 同主键改排序字段后查询 | 期望替换的版本归入同组 | PRIMARY KEY 不保证唯一
CH-02 | 后台合并未完成 | system.parts 与 FINAL 结果 | 同键连续插入两版本 | 按读取契约返回当前版本 | 普通查询暂见多行不必然是重复写
CH-03 | 跨分区更新 | PARTITION BY 与合并范围 | 让新旧版本跨月 | 业务查询结果仍唯一 | 后台合并不跨分区
CH-04 | 异步回执过早 | wait_for_async_insert 与异步插入日志 | 混入解析错误再等待刷盘 | 拒绝可追踪且未误报持久化 | 进入缓冲不代表可查
CH-05 | 重试块变化 | 去重窗口、token 与分块顺序 | 丢回复后打乱行序再提交 | 按事件对账没有意外重复 | 块去重不等同业务键去重
CH-06 | 小批次积压 | 活跃 parts 与合并队列 | 固定总量改变批大小 | 停止突发后合并追平 | 只看每秒行数会漏掉元数据压力

## 并发边界与故障恢复

以 MergeTree 家族和自管 Distributed 表为范围，先核对服务端版本、系统表字段与云端限制。

[replication_queue](https://clickhouse.com/docs/operations/system-tables/replication_queue) · [mutations](https://clickhouse.com/docs/operations/system-tables/mutations) · [distributed](https://clickhouse.com/docs/engines/table-engines/special/distributed) · [query-optimization](https://clickhouse.com/docs/optimize/query-optimization) · [replacingmergetree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree) · [asynchronous-inserts](https://clickhouse.com/docs/optimize/asynchronous-inserts) · [deduplicating-inserts-on-retries](https://clickhouse.com/docs/guides/developer/deduplicating-inserts-on-retries)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
CH-07 | 稀疏索引未裁剪 | EXPLAIN indexes=1 和 read_rows | 同一范围对照排序键前缀与尾列过滤 | 按读粒度估算放大与尾延迟 | 返回一行仍可能读大量 granule
CH-08 | 宽列读取放大 | read_bytes 与 PREWHERE 阶段 | 相同选择率分别取键列和大正文 | 确认过滤能否推迟大列读取 | 优化器可能已自动下推
CH-09 | 异步变更滞留 | system.mutations 的 is_done、latest_fail_reason | 并行插入时提交小范围更新，等待完成 | 按目标分区复查并记录完成窗口 | parts_to_do 为零未必最终完成
CH-10 | 复制队列重试 | replication_queue 的 num_tries、last_exception | 暂停隔离副本消费再恢复 | 最老任务年龄回落且各副本对账 | 瞬时队列长度不表示持续落后
CH-11 | 分布式本地暂存 | distribution_queue 与目标分片行数 | 暂缓远端接收后恢复发送 | 确认回执与远端可见间隔及队列清零 | 前台同步插入走不同路径
CH-12 | 跨片聚合内存倾斜 | 发起节点 memory_usage、分组基数和异常码 | 总行数不变提高分组唯一值 | 协调端无越预算，溢写后结果完整 | 分片各自有余量仍可能合并失败
