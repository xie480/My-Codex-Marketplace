# 限流熔断与重试

先画出调用层级和有效策略顺序，Resilience4j 参数仅用于对应实现。

## 检查与复验

[timeouts-retries-and-backoff-with-jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) · [circuitbreaker](https://resilience4j.readme.io/docs/circuitbreaker) · [ratelimiter](https://resilience4j.readme.io/docs/ratelimiter)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
RES-01 | 多层重试乘积 | SDK、代理和应用实际次数 | 只让末端失败并数物理请求 | 总尝试受统一预算限制 | 每层各重试一次不只多一次
RES-02 | 退避同步 | 实际重试时间桶与随机范围 | 一批客户端同时收到限流 | 恢复时无同步尖峰 | 指数增长不必然错峰
RES-03 | 剩余时间负债 | 退避时刻和截止时间 | 最后一次等待超过剩余期限 | 不再启动无意义请求 | 单次超时不限制总时长
RES-04 | 熔断采样污染 | 计入错误的异常及最小调用数 | 混合业务拒绝和基础设施错误 | 按声明分类开断 | 合法拒绝不一定是依赖故障
RES-05 | 半开探针洪峰 | 每实例允许探测数 | 多个实例同时进入半开 | 合计探测不淹没恢复端 | 本地限额不是全局限额
RES-06 | 速率与在途混淆 | 令牌补充与并发占用 | 固定速率拉长服务时间 | 在途上限和等待分别受控 | 限速不保证连接池安全

## 并发边界与故障恢复

对照实际 SDK 和 Resilience4j 版本记录装饰器顺序、实例数量及配置作用域。先定义可重试操作。

[bulkhead](https://resilience4j.readme.io/docs/bulkhead) · [retry](https://resilience4j.readme.io/docs/retry) · [timeouts-retries-and-backoff-with-jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) · [circuitbreaker](https://resilience4j.readme.io/docs/circuitbreaker) · [ratelimiter](https://resilience4j.readme.io/docs/ratelimiter)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
RES-07 | 装饰顺序放大统计 | Retry 和 CircuitBreaker 嵌套、调用计数 | 前两次失败末次成功后比较采样 | 按尝试或按业务计数与约定一致 | 相同错误率阈值口径可不同
RES-08 | 隔离舱排队拖尾 | Bulkhead 等待上限、拒绝与剩余时间 | 填满许可后送短期限请求 | 过期工作不在释放许可后重新执行 | 排队未必比拒绝合适
RES-09 | 按实例限流超卖 | 每副本许可和全局业务配额 | 相同总流量从单实例扩至多实例 | 按目标作用域汇总实际放行量 | 局部保护无需保证全局配额
RES-10 | 周期边界双突发 | limitRefreshPeriod 及毫秒级启动分布 | 在刷新前后集中发送两批 | 检验下游短窗峰值与恢复 | 整秒均值可能完全合规
RES-11 | 慢成功触发熔断 | slowCallDurationThreshold 和滑窗慢调用数 | 保持成功率只延长部分响应 | 开关变化与慢调用阈值一致 | 仅统计异常会误判
RES-12 | 结果重试重复提交 | retryOnResult、响应码和业务结果键 | 先成功落账再返回可重试结果 | 多次尝试只产生一笔终态 | 无异常返回也可触发重试
