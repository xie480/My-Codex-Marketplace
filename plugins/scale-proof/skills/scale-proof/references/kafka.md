# Kafka · 分区、事务和位点

按集群与客户端版本核对默认值。每次记录 Topic、分区、offset、组代次、已提交位点和业务流水的脱敏关联；事务保证限于参与事务的资源。

## 生产与副本

[design](https://kafka.apache.org/41/design/design/) · [producer-configs](https://kafka.apache.org/41/configuration/producer-configs/) · [topic-configs](https://kafka.apache.org/41/configuration/topic-configs/)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
KF-01 | 确认强度不足 | acks 与 min.insync.replicas | 减少隔离 ISR 后生产 | 成功语义符合持久性要求
KF-02 | 重试乱序 | 幂等开关和 max.in.flight | 首批超时后第二批先完成 | 同分区顺序满足约定
KF-03 | 逻辑重复 | 重启后应用重新 send | 确认前中断生产者并恢复 | 业务重发也被下游识别
KF-04 | 热分区 | key 分布与每分区吞吐 | 单大客户与均匀输入对照 | 最热分区积压可排空
KF-05 | 扩分区改映射 | 分区器及键版本 | 增分区前后发送同一键 | 历史新旧事件不会倒序覆盖
KF-06 | 缓冲耗尽 | buffer.memory、max.block.ms | 限制 Broker 吞吐 | 调用阻塞受限，失败有记录
KF-07 | 批处理长尾 | linger.ms、batch.size 与压缩 | 低流量及突发分别测 | 端到端延迟与 CPU 满足目标
KF-08 | 超大记录 | 生产、Topic 与拉取字节限制 | 发送压缩前后临界大小 | 可接受记录可取回，拒绝项明确

## 事务与位点

[design](https://kafka.apache.org/41/design/design/) · [producer-configs](https://kafka.apache.org/41/configuration/producer-configs/) · [consumer-configs](https://kafka.apache.org/41/configuration/consumer-configs/)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
KF-09 | 事务身份冲突 | transactional.id 生命周期 | 并发启动同标识实例 | 旧写者被隔离，合法实例不互踢
KF-10 | 中止记录泄漏 | 消费者 isolation.level | 同批提交与中止对照 | 需事务可见性的读者只处理提交项
KF-11 | 长事务拖住读取 | 事务超时与 LSO | 事务打开后继续写同分区 | 解释可读边界，超时后推进
KF-12 | 读写事务割裂 | sendOffsetsToTransaction 与输出 | 发送后提交前终止 | 结果和消费进度共同生效或重做
KF-13 | 外部数据库副作用 | 本地唯一键及位点提交顺序 | DB 提交后退出 | 重放只产生一次业务效果
KF-14 | 自动提交超前 | poll 后异步队列和提交时间 | 任务未完再次 poll 并停机 | 未完成记录重启后仍可处理
KF-15 | 并发乱序提交 | 连续完成水位和下一待取位点 | 后项先完成、前项失败 | 提交不跨空洞
KF-16 | 异步提交回调 | commitAsync 的失败重试逻辑 | 旧回调延后到达 | 过时重试不回退新位点

## 组管理与恢复

[consumer-configs](https://kafka.apache.org/41/configuration/consumer-configs/) · [topic-configs](https://kafka.apache.org/41/configuration/topic-configs/)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
KF-17 | 长处理被撤销 | max.poll.interval.ms 与批量耗时 | 刻意跨越轮询间隔 | 旧代工作受控，新成员接管
KF-18 | 撤销与丢失混同 | rebalance listener 回调 | 分别优雅退出和失联 | 失权后不继续提交或覆盖
KF-19 | 暂停不再恢复 | pause/resume 及轮询线程 | 处理队列达高水位再清空 | 暂停分区恢复且心跳正常
KF-20 | 初始位点误选 | auto.offset.reset、组名变更 | 用无位点新组消费历史 | 起始记录符合迁移方案
KF-21 | 保留期缺口 | log start offset 与消费位置 | 积压超过测试保留窗口 | 缺失可告警，禁止静默跳过
KF-22 | 压缩日志误作流水 | cleanup.policy 与墓碑保留期 | 更新、删除、压缩后重建 | 重建状态一致，无删除复活
KF-23 | 毒记录卡死 | 反序列化异常处理与隔离 Topic | 坏记录夹在两条合法记录间 | 坏项可追踪，合法项按策略继续
KF-24 | 追赶能力不足 | 分区 lag、消费速率与上游增速 | 暂停一段时间再恢复 | 最慢分区在恢复目标内追平

## 复验示例

验证 KF-15 时在同一分区写入偏移 40、41、42，阻塞 41，先让 40 和 42 完成。此时提交的下一待取位置不得越过 41。重启组成员后核对 41 必须被处理，42 即使重放也不重复产生业务结果。不要用其他分区的最大位点推导此分区进度。

## 边界与恢复复验

[monitoring](https://kafka.apache.org/41/operations/monitoring/)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
KF-25 | 副本长期不同步 | UnderReplicatedPartitions 与 ISR 变动速率 | 副本短时受限后恢复流量 | 同步集合恢复，不能只读进程存活
KF-26 | 控制面异常 | ActiveControllerCount 与元数据传播时间 | 计划内领导者切换前后观测 | 收敛后活跃控制器唯一，各 Broker 元数据一致
KF-27 | 请求延迟归因 | RequestQueueTimeMs、LocalTimeMs 与 RemoteTimeMs | 对比低流量与写入平台期 | 排队、落盘和副本等待分别解释，不能相加各自 P99
KF-28 | 配额掩盖容量 | 按客户端采集 throttle-time 与请求吞吐 | 相同负载对照隔离客户端配额 | 限额触发明确标环境约束，不外推 Broker 极限
