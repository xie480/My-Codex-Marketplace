# Kotlin 协程

限 kotlinx.coroutines，区分普通父任务、Supervisor 与冷 Flow。

## 检查与复验

[cancellation-and-timeouts.html](https://kotlinlang.org/docs/cancellation-and-timeouts.html) · [flow.html](https://kotlinlang.org/docs/flow.html) · [exception-handling.html](https://kotlinlang.org/docs/exception-handling.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
KT-01 | 阻塞取消 | 计算循环的 ensureActive 或挂起点 | 启动长计算后 cancelAndJoin | 在期限内退出 | 取消是协作式的
KT-02 | 取消被错误处理吞掉 | CancellationException 捕获路径 | 等待中取消并检查重试 | 不把取消转为业务重试 | 捕获 Exception 也可能包含取消
KT-03 | 子任务故障扩散 | coroutineScope 与 supervisorScope | 一个子任务失败另一个写入 | 兄弟任务行为符合约定 | Supervisor 不自动处理全部异常
KT-04 | 异步异常无人消费 | async 返回值与 await 归属 | 让子任务在监督域失败 | 异常有明确接收者 | 安装全局处理器不保证观察 async 结果
KT-05 | 冷流重复副作用 | flow 内请求与收集次数 | 两个订阅者先后进入 | 请求次数符合共享约定 | 冷流每次收集可重新运行
KT-06 | 最新值取消旧处理 | collectLatest 与持久化边界 | 连续发值中断前项 | 不可丢动作有独立提交路径 | 适合渲染的取消不适合记账

## 并发边界与故障恢复

以 kotlinx.coroutines 1.x 为范围，区分结构化协程、StateFlow 与 SharedFlow，记录 dispatcher 和订阅者生命周期。

[shared-mutable-state-and-concurrency.html](https://kotlinlang.org/docs/shared-mutable-state-and-concurrency.html) · [-shared-flow](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-shared-flow/) · [-state-flow](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines.flow/-state-flow/) · [cancellation-and-timeouts.html](https://kotlinlang.org/docs/cancellation-and-timeouts.html) · [flow.html](https://kotlinlang.org/docs/flow.html) · [exception-handling.html](https://kotlinlang.org/docs/exception-handling.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
KT-07 | 共享计数丢更新 | volatile 变量与复合自增 | 在多线程调度器并行累计已知次数 | 终值与完成任务数相符 | 可见性不能保证复合操作原子
KT-08 | 粗细粒度切换开销 | withContext 次数与线程限制 | 同一状态更新按条和按批切换 | 结果一致时核对调度开销 | 单线程约束可用于保护状态
KT-09 | 无订阅时丢事件 | SharedFlow replay 与 tryEmit 返回值 | 先发送再建立第一个订阅者 | 关键事件可按约定补取 | 返回 true 仍可能没有接收者
KT-10 | 慢订阅者拖累生产者 | extraBufferCapacity、溢出策略和 emit 时长 | 暂停一个订阅者再恢复 | 记录生产阻塞或丢弃序号 | 没有订阅者时行为不同
KT-11 | 状态等值合并 | StateFlow 的 equals 和原地修改 | 复用对象改变内部字段再赋回 | 订阅视图与最终状态一致 | 连续相同事件应单独定义语义
KT-12 | 缓冲改变处理交错 | buffer 前后处理时间线和异常边界 | 下游变慢后中途取消 | 在途元素是否可丢符合业务承诺 | 上游 emit 完成不保证下游已提交
