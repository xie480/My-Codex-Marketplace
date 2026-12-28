# Redis · 缓存、原子操作与故障恢复

先区分缓存、协调服务与持久数据。记录拓扑、读副本策略、淘汰配置和允许陈旧时间。官方链接说明机制，跨库一致性以业务承诺为准。

## 读写一致性

[client-side-caching](https://redis.io/docs/latest/develop/use/client-side-caching/) · [replication](https://redis.io/docs/latest/operate/oss_and_stack/management/replication/) · [transactions](https://redis.io/docs/latest/develop/using-commands/transactions/)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RD-01 | 旁路缓存旧值回填 | 查 miss 后 SELECT 与 SET 的顺序 | 暂停旧读，提交新版本并 DEL，再放行 | 版本不倒退或在约定时间内收敛
RD-02 | 提交前失效 | 查事务回调与回滚路径 | DEL 后、COMMIT 前插入读请求 | 回滚和提交两条路径都无长期脏值
RD-03 | 删除失败被吞 | 核对 outbox、重试标识与 TTL | 提交成功后让缓存短暂不可达 | 有补偿证据，恢复后旧值按期消失
RD-04 | 负缓存遮蔽新对象 | 查空值编码及创建后失效 | 先查不存在，再创建同键 | 新对象按写后读约定可见
RD-05 | 本地跟踪断连 | 查 CLIENT TRACKING 与连接重建 | 断开失效通知连接并修改键 | 重连后不继续使用失联期旧副本
RD-06 | 热点同时过期 | 查 singleflight、等待超时与空值策略 | 并发命中刚过期键并让首个加载失败 | 回源峰值受限，等待者能退出
RD-07 | 副本延迟 | 核对读路由、复制偏移与一致性要求 | 写后立即从落后副本读取 | 强读走正确路径，弱读不超窗口

## 锁与脚本

[distributed-locks](https://redis.io/docs/latest/develop/clients/patterns/distributed-locks/) · [programmability](https://redis.io/docs/latest/develop/programmability/) · [transactions](https://redis.io/docs/latest/develop/using-commands/transactions/)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RD-08 | 加锁与设租期分离 | 查 SET NX PX 或等价操作 | 客户端取得所有权后立即退出 | 没有永久占用且到期可重获
RD-09 | 误删后继锁 | 查持有标识比较与删除是否原子 | A 过期、B 加锁、A 释放 | B 的标识和租期不受影响
RD-10 | 过期持有者写入 | 查资源端 fencing 或版本条件 | 暂停 A 到续约失败，B 完成后恢复 A | 下游拒绝 A 的过时写
RD-11 | 续约失控 | 查续约线程与取消条件 | 业务异常退出但进程继续 | 续约停止，锁按时释放
RD-12 | 故障切主双持有 | 查复制确认与业务唯一约束 | 隔离副本未同步时演练接管 | 即使双持有也无重复结算
RD-13 | Lua 阻塞其他流量 | 查循环、全量集合读、返回体 | 放大集合并并测小 GET 和 SLOWLOG | 无关请求 P99 与脚本耗时在预算内
RD-14 | 脚本中途错误 | 核对首次写入前的参数和类型检查 | 让后续命令遇到错误类型 | 没有未处理的部分写入
RD-15 | 脚本缓存失效 | 查 EVALSHA 的 NOSCRIPT 处理 | 用全新实例执行热路径 | 能加载重试且结果只生效一次
RD-16 | WATCH 冲突 | 检查 EXEC 空结果与重算逻辑 | 监视后插入竞争更新 | 重新读值、重算或明确失败，重试有界

## 容量与恢复

[replication](https://redis.io/docs/latest/operate/oss_and_stack/management/replication/) · [latency](https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/) · [transactions](https://redis.io/docs/latest/develop/using-commands/transactions/)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RD-17 | 大键回收 | 查 DEL、UNLINK、对象基数 | 删除上限尺寸集合并测相邻指令 | 前台延迟和后台积压均能恢复
RD-18 | 过大 pipeline | 检查批量上限、响应缓冲 | 慢读客户端逐级增大批次 | 内存有界且回复对应原请求
RD-19 | 超时重复计数 | 查 INCR 后断线的重试策略 | 服务端执行后丢回复再提交 | 业务事件只计一次或明确结果未知
RD-20 | 淘汰关键状态 | 核对 maxmemory-policy 和幂等键寿命 | 隔离实例填满至发生淘汰或拒写 | 关键约束仍成立，拒写可见
RD-21 | 连接池枯竭 | 查阻塞消费与普通请求共享池 | 占满阻塞连接后发小请求再取消 | 借用超时受控，连接归还
RD-22 | 复制积压不足 | 查 backlog、全量同步时间和内存 | 短断与长断分别恢复 | 识别增量或全量，追平期间满足资源预算
RD-23 | 热分片 | 查哈希标签、每节点 ops 和延迟 | 同样总量比较均匀键与单租户集中键 | 最热节点也满足目标
RD-24 | 持久化抖动 | 查 AOF 刷盘、快照和 fork 耗时 | 隔离写入平台期触发正常持久化周期 | P99 与写时复制内存未越限

## 复验示例

复验 RD-01 时给加载器加两个仅测试可见的屏障。A 在数据库读到版本 7 后等待，B 提交版本 8 并完成失效，确认独立查询已读到 8 再让 A 回填。第三个客户端走完整读路径，同时记录源版本、缓存版本、剩余 TTL 与第一次稳定读到 8 的时刻。另跑无竞争对照。若出现 7，先与一致性窗口比对，不能仅凭“先更新再删除”认定安全。

[pipelining](https://redis.io/docs/latest/develop/using-commands/pipelining/) · [eviction](https://redis.io/docs/latest/develop/reference/eviction/)

## 边界与恢复复验

[scaling](https://redis.io/docs/latest/operate/oss_and_stack/management/scaling/) · [wait](https://redis.io/docs/latest/commands/wait/)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RD-25 | 集群槽未覆盖 | 逐节点核对 CLUSTER INFO 的 assigned、ok 与 fail 槽 | 三主分别配置连续区间，待 gossip 收敛 | 16384 槽完整且各节点视图一致，未就绪不发业务流量
RD-26 | 客户端误处理 MOVED | 路由缓存、键槽及重定向次数 | 固定键先发非所属主再发正确节点 | 更新映射后正确执行，后续不持续重定向
RD-27 | 迁槽期间 ASK | ASKING 与连接复用路径 | 独立集群迁移指定测试槽时读写 | 临时重定向只影响当前命令，不永久改写槽归属
RD-28 | 跨槽多键原子性 | Lua 的 KEYS、哈希标签与事务键集 | 分别传同槽和异槽键 | 异槽失败不被当作部分成功，同槽不变量成立
RD-29 | 同步确认误读 | 同一连接写入后 WAIT 的返回数 | 延迟副本直到确认超时 | 不足的确认数明确处理，不把收到副本应答当成强一致
