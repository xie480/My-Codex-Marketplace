# Rust Tokio

限 Tokio 1.x 异步运行时，先核对 feature、runtime 类型与通道实现。

## 检查与复验

[macro.select.html](https://docs.rs/tokio/latest/tokio/macro.select.html) · [fn.spawn_blocking.html](https://docs.rs/tokio/latest/tokio/task/fn.spawn_blocking.html) · [channels](https://tokio.rs/tokio/tutorial/channels)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
TK-01 | 阻塞池耗尽 | spawn_blocking 排队时间 | 提交超过许可的 CPU 任务并测轻 I/O | 阻塞工作并发可控 | 线程数大不代表 CPU 足够
TK-02 | 取消已开始的阻塞任务 | JoinHandle.abort 与实际退出时刻 | 任务启动后取消并等待停机 | 有协作退出或明确等待预算 | abort 不保证停止已开始的阻塞函数
TK-03 | 选择分支丢进度 | select 内非取消安全的读取 | 读半条消息时另一分支先完成 | 剩余输入可正确重建 | 重新创建 Future 未必保留进度
TK-04 | 偏置轮询饥饿 | biased 分支次序 | 首分支持续就绪同时请求关闭 | 退出信号按期处理 | 公平不能由有限轮偶然顺序证明
TK-05 | 通道无法关闭 | Sender 克隆与持有者 | 停止生产者后等待 recv 结束 | 最后一个发送端按期释放 | 空队列不等于关闭
TK-06 | 满队列取消丢消息 | send 与 reserve 所有权转移 | 容量耗尽时取消发送 | 未交付值可按约定回收 | 入队成功不等于已处理

## 并发边界与故障恢复

Tokio 1.x，区分 current_thread 与多线程运行时，核对启用的 time、sync 和任务管理特性。

[struct.Mutex.html](https://docs.rs/tokio/latest/tokio/sync/struct.Mutex.html) · [broadcast](https://docs.rs/tokio/latest/tokio/sync/broadcast/) · [enum.MissedTickBehavior.html](https://docs.rs/tokio/latest/tokio/time/enum.MissedTickBehavior.html) · [struct.JoinHandle.html](https://docs.rs/tokio/latest/tokio/task/struct.JoinHandle.html) · [macro.select.html](https://docs.rs/tokio/latest/tokio/macro.select.html) · [fn.spawn_blocking.html](https://docs.rs/tokio/latest/tokio/task/fn.spawn_blocking.html) · [channels](https://tokio.rs/tokio/tutorial/channels)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
TK-07 | 丢弃句柄后任务继续 | JoinHandle 所有者及活跃任务数 | 提前结束父请求，观察子任务写入 | 需停止的任务被取消并等待退出 | drop 句柄可使任务脱离管理
TK-08 | 异步锁跨慢 I/O | MutexGuard 生命周期与排队时间 | 延迟持锁者的外部响应 | 无关访问的阻塞窗口符合设计 | 允许跨 await 不代表应长持锁
TK-09 | 排队取消丢位置 | lock future 与 timeout 重建次数 | 持续让短期限等待者取消再入队 | 统计每个等待者的最大等待 | FIFO 针对仍在排队的请求
TK-10 | 广播慢读丢事件 | broadcast 容量与 Lagged 返回值 | 暂停一接收端直至覆盖旧消息 | 缺口被记录并能恢复状态 | 快接收者成功不能证明全体收到
TK-11 | 错过 tick 后突发 | MissedTickBehavior 与真实启动时间 | 挂起多个周期再恢复调度 | 补跑次数与时间间隔符合任务语义 | 采样任务可能适合跳过旧 tick
TK-12 | 中止未完成即回收 | abort、await 与资源析构顺序 | 任务持许可时中止并立即重新领取 | 确认任务终止后额度恢复 | 发出 abort 不表示析构已完成
