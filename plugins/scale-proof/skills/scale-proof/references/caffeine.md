# Caffeine · 进程内缓存生命周期

核对 Caffeine 版本、Cache 或 LoadingCache、同步或异步视图。尽量用可控 Ticker、受控执行器和加载计数区分时间、调度和可见性。

## 加载与并发

[Population](https://github.com/ben-manes/caffeine/wiki/Population) · [FAQ](https://github.com/ben-manes/caffeine/wiki/FAQ)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
CF-01 | 同键击穿 | getIfPresent 后手工 put | 屏障并发首次读取 | 加载次数满足合并约定
CF-02 | 不同键互阻 | 映射函数内阻塞与哈希冲突 | 一慢一快两键并发 | 无关键等待在预算内
CF-03 | 递归加载 | loader 内回调同一缓存 | 构造 A 等 B、B 等 A | 无永久等待，依赖环可诊断
CF-04 | 失败未来值 | AsyncCache 异常完成路径 | 首次失败后并发重取 | 错误能传播且后续可恢复
CF-05 | 共享 Future 取消 | 调用方超时是否修改共享对象 | 一个等待者取消其余继续 | 其他订阅者符合独立取消语义
CF-06 | 批量缺项 | loadAll 返回键集合与空值处理 | 批次混入不存在键 | 缺失可识别，成功键仍可用
CF-07 | 键可变 | equals、hashCode 及字段修改 | 放入后变更对象再失效 | 能按稳定业务键查删
CF-08 | 共享可变值 | 值对象引用和复制边界 | 一个读者改集合另一个读取 | 无跨请求污染

## 时间与刷新

[Eviction](https://github.com/ben-manes/caffeine/wiki/Eviction) · [Refresh](https://github.com/ben-manes/caffeine/wiki/Refresh)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
CF-09 | 误当定时刷新 | refreshAfterWrite 和触发读 | 跨过阈值先闲置再访问 | 加载时点符合刷新语义
CF-10 | 旧值窗口 | 异步刷新返回与过期时间 | 暂停刷新并多次命中 | 旧值年龄在业务许可内
CF-11 | 刷新异常 | reload 异常记录与旧值保留 | 下游失败后恢复 | 可观测失败且后续更新
CF-12 | 失效竞争 | invalidate 与挂起的刷新 | 先失效再放行旧结果 | 已删除对象不意外复活
CF-13 | 双策略边界 | refreshAfterWrite 与 expireAfterWrite | 分别在两个时点前后读取 | 阻塞与返回旧值行为符合约定
CF-14 | 访问续期 | expireAfterAccess 与热点读取 | 反复命中但源数据变化 | 强时效数据另有失效路径
CF-15 | 异步执行器饱和 | executor 与共享池任务 | 慢加载填满线程再触发刷新 | 等待可控，其他业务不饥饿

## 容量与清理

[Eviction](https://github.com/ben-manes/caffeine/wiki/Eviction) · [Removal](https://github.com/ben-manes/caffeine/wiki/Removal) · [Statistics](https://github.com/ben-manes/caffeine/wiki/Statistics)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
CF-16 | 权重不准 | weigher 与值对象变大 | 加载后扩容集合 | 实际堆与预算一致
CF-17 | 淘汰延迟 | estimatedSize 和维护调度 | 越过上限后触发清理 | 维护完成后达到策略目标
CF-18 | 监听器阻塞 | removalListener 与 evictionListener | 清理时加入慢回调 | 前台耗时与回调积压有界
CF-19 | 移除原因误判 | RemovalCause 分支 | 显式失效、替换、过期分别执行 | 不会清理新值持有的资源
CF-20 | 命中率假象 | recordStats 与后端加载计数 | 冷启动后稳定读再批量失效 | 区分命中、合并等待和真实回源
CF-21 | 多实例不一致 | 各实例失效订阅与 TTL | 漏掉一个实例通知 | 该实例按期收敛或被隔离

## 复验示例

核对 CF-10 至 CF-13 时把测试时钟推进到刷新门槛之后，首次读取触发加载，用未完成的 Future 控制刷新。加载期间失效或写入新版本，然后完成旧 Future。分开记录调用返回值、异步完成结果和最终 asMap 视图。无需真实睡眠，也不要把 estimatedSize 当作可见性证据。

## 边界与恢复复验

[Testing](https://github.com/ben-manes/caffeine/wiki/Testing)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
CF-22 | 时间测试不确定 | Ticker 来源和刷新执行器 | 用可控时钟推进到时限前一刻与边界 | 不依赖墙钟睡眠，能区分过期判定与实际清扫
CF-23 | 异步监听器断言抢跑 | 事件通知线程与测试结束点 | 暂停监听执行器直到替换完成 | 释放后核对通知与原因，不能用瞬时空队列证明无通知
CF-24 | 弱引用清理误判 | 强引用保留者与引用队列 | 分别保留和解除外部引用，再等待回收证据 | 未确认回收前标未覆盖，不假设一次 GC 即生效
CF-25 | 统计测量错窗 | recordStats 的累计快照和后台任务完成点 | 同一缓存先预热再取两端快照差 | 仅计算本窗口增量，异步刷新成本另计
