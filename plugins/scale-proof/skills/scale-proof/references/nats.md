# NATS JetStream · 复制、重投与流量控制

先确认使用 Core NATS 还是 JetStream，Core publish 不能证明已持久化。区分路由连接、元数据组、流与消费者各自的领导者和副本。

## 集群放置与恢复

[clustering](https://docs.nats.io/running-a-nats-service/configuration/clustering) · [jetstream_clustering](https://docs.nats.io/running-a-nats-service/configuration/clustering/jetstream_clustering)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
NT-01 | 路由缺边 | cluster.name、routes 与 routez | 三个节点不同顺序启动 | 各节点识别全部成员，路由池规模符合版本配置
NT-02 | 元数据组选主过早 | 启动日志与创建流的 API 错误码 | 刚出现 leader 即请求三副本 | 放置不足明确失败，仅在截止内等待就绪
NT-03 | 副本落后 | stream info 的 replicas.current 和 lag | 写入期间恢复已离线节点 | 等待副本追平后才开始容错计量
NT-04 | 节点标签不匹配 | placement.tags 与存储类型 | 请求不存在的约束组合 | 配置错误显式暴露，不降到单副本
NT-05 | 领导者更换 | 流领导者标识和发布确认序号 | 在可丢弃集群演练切换 | 已确认序号无空洞，未知结果可核对
NT-06 | 少数分区写入 | 流复制因子与可用投票数 | 授权隔离三副本中的多数 | 无法取得多数时不误报持久化成功

## 发布与保留

[streams](https://docs.nats.io/nats-concepts/jetstream/streams) · [model_deep_dive](https://docs.nats.io/using-nats/developer/develop_jetstream/model_deep_dive)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
NT-07 | 去重键作用域 | Nats-Msg-Id 与流名 | 同 ID 不同载荷重发 | 识别同一消息身份，不把新业务复用旧 ID
NT-08 | 去重过期 | duplicate_window 与生产者重放周期 | 在窗口内外重放同一事件 | 窗口外由业务幂等承担重复
NT-09 | 乐观发布竞争 | expected last subject sequence | 两生产者基于同一尾序号写入 | 冲突可识别，重算后才继续
NT-10 | InterestPolicy 提前移除 | 创建消费者与投递先后 | 无兴趣时先发布再订阅 | 历史可读性符合约定
NT-11 | WorkQueuePolicy 重叠 | 消费者过滤主题交集 | 注册两个重叠过滤器 | 识别被拒绝的配置，分工范围无缺口
NT-12 | 容量丢弃策略 | max_bytes、max_msgs、discard | 连续写至最小边界 | 拒绝或丢弃老数据能按序号核对
NT-13 | 保留年龄 | MaxAge 与最长积压周期 | 消费者暂停跨过期时间 | 过期缺口有告警和补数方案

## 消费进度

[consumers](https://docs.nats.io/nats-concepts/jetstream/consumers) · [model_deep_dive](https://docs.nats.io/using-nats/developer/develop_jetstream/model_deep_dive)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
NT-14 | AckWait 太短 | 处理分位、inProgress 与 BackOff | 长任务跨确认时限 | 续期有效或重投不重复结算
NT-15 | 负确认立即重投 | nak 与延迟参数 | 令下游暂时失败 | 重试峰值受控，恢复后排空
NT-16 | 累计确认越界 | AckAll 与并行拉取 | 低序号任务延迟，高序号先完成 | 不跨越未完成业务的确认边界
NT-17 | 待确认上限 | MaxAckPending 与在途任务 | 暂停确认直至达到上限 | 停止派发有据可查，确认后恢复
NT-18 | 拉取请求积压 | MaxWaiting、过期时间与批量 | 空流中多客户端反复拉取 | 过期请求释放，不无限堆积
NT-19 | 投递上限 | MaxDeliver 与 advisory 订阅 | 同一消息持续拒绝 | 达到上限后可定位原消息，隔离流程可重入
NT-20 | 消费确认丢失 | 双向确认回执与业务提交 | 落库后中断客户端再恢复耐久消费者 | 副作用唯一，最终待确认清零
