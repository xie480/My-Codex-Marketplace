# Java · 并发原语、执行器与 JVM

先记录 JDK 版本、容器配额与使用的执行器。并发语义用受控交错证明，停顿和泄漏用 JFR、线程栈及同负载存活集佐证。

## 内存可见性与同步

[package-summary](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/package-summary.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
JV-01 | 不安全发布 | 构造中注册回调或逸出 this | 初始化中触发读取 | 不观察到半初始化字段
JV-02 | 停止信号丢失 | 循环读普通字段与写入线程 | JIT 热身后反复停止 | 有 happens-before 证据且按时退出
JV-03 | 复合计数 | volatile 自增或先检查再写 | 屏障后同步递增 | 最终值等于有效次数
JV-04 | 并发 Map 复合操作 | containsKey 后 put 副作用 | 同键同时初始化 | 业务初始化符合唯一性
JV-05 | 可变值跨线程共享 | ConcurrentHashMap 内非线程安全集合 | 并发追加与遍历 | 终态不丢元素，无越界
JV-06 | CAS 版本回绕 | 只比较引用的状态转换 | 暂停旧操作，执行 A→B→A | 禁止的过时提交被拒绝
JV-07 | 交叉锁顺序 | 线程栈与锁拥有者 | 反向更新两对象 | 没有永久等待环
JV-08 | 条件等待误唤醒 | await 外侧谓词与 signal 时机 | 多等待者只放一个资源 | 仅满足谓词者消费
JV-09 | 中断被吞 | InterruptedException 后继续循环 | 等待期间取消 | 按取消契约退出或传播标识
JV-10 | 许可泄漏 | Semaphore 获取结果与 finally | 超时、异常、成功三条路径 | 许可既不丢失也不多还

## 线程池与异步链

[ThreadPoolExecutor](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ThreadPoolExecutor.html) · [CompletableFuture](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/CompletableFuture.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
JV-11 | 无界排队 | workQueue、核心数与等待时间 | 阻塞服务后持续提交 | 积压和排队时间在预算内
JV-12 | 拒绝静默丢失 | RejectedExecutionHandler、submit 返回值 | 填满队列再提交 | 每个任务可对账，Future 不永久挂起
JV-13 | 调用者执行反压 | CallerRunsPolicy 所在线程 | 从事件循环触发饱和 | 关键线程不被慢任务拖死
JV-14 | 同池嵌套等待 | 任务中 join 同执行器子任务 | 占满工作线程再提交子任务 | 能推进或有界退出
JV-15 | 共享池饥饿 | 异步阶段默认 commonPool | 阻塞其中一组并测无关任务 | 无关链路满足 SLO
JV-16 | 异步异常遗失 | handle、exceptionally、allOf | 其中一个阶段失败 | 错误归属明确，不误报整批成功
JV-17 | 超时后仍有副作用 | orTimeout 与实际 I/O 取消 | 外层超时再放行写入 | 晚到写可控且可对账
JV-18 | 停机丢任务 | shutdown、awaitTermination、队列 | 有积压时优雅关闭 | 已接收任务完成或明确移交

## 运行时资源

[virtual-threads](https://docs.oracle.com/en/java/javase/21/core/virtual-threads.html) · [troubleshoot](https://docs.oracle.com/en/java/javase/21/troubleshoot/)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
JV-19 | 虚拟线程阻塞 | 实际 JDK 的固定载体行为与 JFR | 锁内慢 I/O 并测轻任务 | 依实测判断载体是否成为瓶颈
JV-20 | 下游并发失控 | 每任务虚拟线程与连接上限 | 放大任务数并限制连接 | 借用等待有界，取消能回收
JV-21 | ThreadLocal 污染 | 池线程上下文设置及 remove | 小池连续交替租户并抛异常 | 无上下文串用
JV-22 | 堆保留 | GC 后存活集和支配引用 | 相同负载多轮升降 | 低水位稳定或能解释增长
JV-23 | 堆外内存 | DirectBuffer、RSS 与本地内存统计 | 大包传输及中途断开 | 缓冲与进程内存回到预算
JV-24 | 暂停误归因 | GC 暂停、CPU 限流和请求时间线 | 同负载对齐长尾尖峰 | 瓶颈判断有同窗证据和对照组

## 复验示例

复验 JV-14 时将测试池限制为 N 个工作线程，N 个外层任务全部到达屏障后再向同池提交子任务。由池外看门狗限时取两次线程栈，核对 active、队列和完成计数。若外层均等待子任务且两次没有进度，保留等待链，再用独立执行器对照。取消任务并确认测试进程可退出。

## 边界与恢复复验

[Flow](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/Flow.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
JV-25 | 响应式超额生产 | Flow.Subscription.request 的累计需求 | 先请求一项，消费暂停后再申请多项 | 已接收 onNext 不超过累计需求
JV-26 | 零或负需求 | request 参数与订阅错误路径 | 分别请求 0 和负数 | 按协议收到参数错误，不进入无限派发
JV-27 | 取消后资源残留 | cancel 到上游任务停止的时间线 | 处理中取消并等待在途释放 | 允许并发中的信号结束，最终无新生产
JV-28 | 终止重复 | onError、onComplete 与排队信号 | 错误与正常结束同时到达 | 每订阅至多一个终止信号，后续无新值
