# 可观测与可靠性证据

按实际指标类型、采样、导出路径和服务目标复核，采集缺口单列。

## 检查与复验

[histograms](https://prometheus.io/docs/practices/histograms/) · [instrumentation](https://prometheus.io/docs/practices/instrumentation/) · [resiliency](https://opentelemetry.io/docs/collector/resiliency/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
TEL-01 | 尾延迟合并偏差 | 直方图桶边界与请求数 | 两实例构造不等量快慢样本 | 同口径聚合后重新求分位 | 平均各实例 P99 不成立
TEL-02 | 阈值落在宽桶 | SLO 边界与桶上限 | 令样本集中在门槛两侧 | 明确插值误差或直接统计达标数 | 估计分位不能精确判临界值
TEL-03 | 错误分母缺失 | 入口计数与完成计数 | 混入网关拒绝和客户端超时 | 按同一观测边界对账 | 服务日志无错不代表用户成功
TEL-04 | 计数器重置 | 实例级 counter 与重启时刻 | 平台期滚动替换单实例 | 先处理各序列重置再汇总 | 总量差分会掩盖重启
TEL-05 | 标签基数失控 | 活跃序列和标签模板 | 固定吞吐扩大合成 ID 数 | 时序数量随有限维度增长 | 低 QPS 也可产生高基数
TEL-06 | 遥测反压 | Collector 队列、失败和导出丢弃 | 短暂停用隔离接收端再恢复 | 业务不被拖死且能量化缺口 | 无 trace 不能推断请求没执行

## 并发边界与故障恢复

以 Prometheus 与 OpenTelemetry Collector 为例，核实抓取周期、规则求值和导出队列是否持久化。验证监控链本身时另留独立计数。

[functions](https://prometheus.io/docs/prometheus/latest/querying/functions/) · [alerting_rules](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/) · [histograms](https://prometheus.io/docs/practices/histograms/) · [instrumentation](https://prometheus.io/docs/practices/instrumentation/) · [resiliency](https://opentelemetry.io/docs/collector/resiliency/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
TEL-07 | 无序列被当零 | up、absent_over_time 与实际流量 | 中断一次采集并保持业务运行 | 缺测窗口明确标记未知 | 零错误与无采样不能合并
TEL-08 | 短脉冲漏报警 | 抓取间隔、规则周期和 for | 注入短于及长于阈值的持续异常 | 核对首次观测、触发与解除时刻 | 未达到持续时间可按设计不告警
TEL-09 | 实例聚合掩盖局部失效 | 逐实例请求量、状态和延迟桶 | 仅拖慢一个低流量副本 | 局部风险能按责任范围定位 | 全局 SLO 未必已违约
TEL-10 | 失败重启丢导出队列 | 持久化配置和已接收未发送量 | 断开后端后重启采集器再恢复 | 按独立序号核对缺口和重传 | 内存队列无跨进程保证
TEL-11 | 恢复速率不足 | 入队速率、导出速率和最老样本年龄 | 恢复后端同时保持正常写入 | 积压在规定窗口内清空 | 导出恢复非零并不表示追平
TEL-12 | 告警身份不断变化 | 规则标签模板与 pending 序列 | 让同一故障的测量值每轮变化 | 稳定身份可累积持续时间 | 动态说明放在 annotations 不改变身份
