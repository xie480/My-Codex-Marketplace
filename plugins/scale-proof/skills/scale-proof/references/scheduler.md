# 分布式调度

以 Kubernetes Job 和 CronJob 为参照，其他调度器先核对错过触发、并发和补跑语义。

## 检查与复验

[cron-jobs](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) · [job](https://kubernetes.io/docs/concepts/workloads/controllers/job/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
JOB-01 | 重复触发 | 逻辑计划时刻与业务键 | 同一窗口启动两个执行实例 | 同一分区只提交一次 | Pod 身份不能代表调度窗口
JOB-02 | 禁止重叠导致漏跑 | Forbid 与上次执行结束时间 | 任务跨过下个计划点 | 遗漏窗口按契约补齐或记录 | 没有并发不等于没有漏跑
JOB-03 | 替换任务残写 | Replace 与租约代次 | 旧任务清理时新任务先提交 | 旧代不能覆盖新结果 | 控制器删除不代表旧进程立即停止
JOB-04 | 暂停后洪峰 | suspend 与 startingDeadlineSeconds | 暂停数轮后恢复 | 补跑量受控且优先级正确 | 恢复不是只跑下一轮
JOB-05 | 失败重试放大 | backoffLimit 和业务内重试 | 单分片持续失败 | 总尝试次数与终止期限受控 | 控制器只统计其管理的失败
JOB-06 | 时区边界 | timeZone 与业务日期分区 | 测试夏令时重复或跳过小时 | 按业务日历对账 | 两个本地时间可指向不同瞬间

## 并发边界与故障恢复

以下针对 Kubernetes Job 与 CronJob。按服务端版本确认 Indexed、失败策略、完成条件和历史清理功能。

[cron-jobs](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) · [job](https://kubernetes.io/docs/concepts/workloads/controllers/job/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
JOB-07 | 同分片多 Pod | completion index、Pod UID 和提交标记 | 旧执行尚未退出时启动替代者 | 同索引成功效果仅一份 | 并行分片可独立成功
JOB-08 | 截止期限截断重试 | activeDeadlineSeconds、backoffLimit 与状态 | 持续瞬态失败直至任务期限 | 截止后停止补跑，部分进度可恢复 | 剩余重试次数不延长期限
JOB-09 | 容器重启漏计 | restartPolicy、restartCount 和 Pod 数 | 在同一 Pod 内失败再成功 | 按进程尝试次数对账副作用 | 一个 Pod 不代表执行一次
JOB-10 | 永久错误挤占预算 | podFailurePolicy 规则顺序和退出码 | 混合不可恢复输入与可重试中断 | 每类失败按约定终止或补跑 | 策略需核实 restartPolicy
JOB-11 | 历史清理抢走证据 | TTL、历史上限与采集水位 | 连续完成短任务跨越保留数 | 清理前已留存最终业务结果 | 查不到 Job 不表示从未运行
JOB-12 | 跨调度器重复覆盖 | 两个 CronJob 的 UID 与逻辑批次 | 同时间窗触发新旧两份调度定义 | 同业务周期的去重跨定义生效 | Forbid 只约束同一 CronJob
