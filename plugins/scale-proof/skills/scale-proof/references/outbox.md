# Saga 与事务发件箱

限跨资源提交或补偿链，单库事务不要求引入协调器。

## 检查与复验

[transactional-outbox.html](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html) · [saga-orchestration.html](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga-orchestration.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
OB-01 | 业务与事件双写 | 事务连接与 outbox 行 | 业务写后、事件落库前中断 | 两者共同提交或回滚 | 同方法调用不等于同事务
OB-02 | 转发确认缺口 | 事件 ID 和已发标识 | Broker 确认后进程退出 | 重发保持身份且下游去重 | 唯一消息 ID 不保证外部扣款一次
OB-03 | 并行转发乱序 | 聚合键与事件版本 | 阻塞版本 N 先发下一版 | 消费者可拒绝或补齐缺口 | 仅按自增 ID 取批不保证提交顺序
OB-04 | 发件箱清理过早 | 清理水位和未确认行 | 暂停转发跨清理周期 | 恢复后未交付项仍可重放 | 创建时间不能证明已消费
OB-05 | 补偿非幂等 | 补偿键与原操作凭证 | 重复投递取消指令 | 仅撤回原操作贡献 | 恢复旧快照会覆盖并行变更
OB-06 | 晚到成功 | 协调状态机与回调代次 | 超时进入补偿后再交付成功回执 | 状态最终收敛并可核对 | 超时不代表远端未执行

## 并发边界与故障恢复

适用于数据库提交后异步发布或多服务补偿，先约定投递语义、去重期限和最终状态。按实际 Broker 与编排器版本取证。

[transactional-outbox.html](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html) · [saga-orchestration.html](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/saga-orchestration.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
OB-07 | 消费者去重提前提交 | 收件记录和业务写事务边界 | 写完去重键后让业务更新失败 | 重投仍可完成原操作 | 仅检查重复数量会漏掉一次都未完成
OB-08 | 租约过期旧转发者回写 | 领取代次与状态更新条件 | 暂停转发者直至新实例接管再恢复 | 旧代不能覆盖新终态 | 消息去重不保护任务行
OB-09 | 毒事件堵塞后续 | 分区、最老未发年龄与失败码 | 加入不可解析事件再提交独立聚合事件 | 独立键可推进，同键顺序符合合同 | 严格全序允许阻塞但需可恢复
OB-10 | 重放超出去重期限 | 事件归档期和消费侧键 TTL | 在键过期后重放已结算事件 | 账本约束或人工重放流程阻止重复结算 | 正常重投窗口短不代表历史重放安全
OB-11 | 补偿覆盖后续修改 | 补偿谓词和资源版本 | 预留失败后先发生另一合法修改再补偿 | 仅撤销本次占用量 | 整行恢复旧快照可能丢其他事务
OB-12 | 编排器重启丢进度 | 持久步骤状态、关联键和等待期限 | 下游完成后重启编排实例再送回调 | 从已确认步骤继续且收敛到单个终态 | 内存中成功标志无法证明恢复
