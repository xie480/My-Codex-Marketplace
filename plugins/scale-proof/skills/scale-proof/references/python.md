# Python · asyncio、执行器与内存

先记录解释器版本、事件循环、进程模型和可选依赖。区分事件循环延迟、线程池队列、进程 RSS 和 Python 分配。

## 协程生命周期

[asyncio-task](https://docs.python.org/3/library/asyncio-task.html) · [asyncio-queue](https://docs.python.org/3/library/asyncio-queue.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
PY-01 | 任务失去引用 | create_task 与后台任务集合 | 请求结束后执行 GC | 任务按契约完成或取消，例外有人接收
PY-02 | 兄弟任务失控 | gather 与 TaskGroup 异常路径 | 一路失败另一路延后写 | 其余任务的取消或继续符合事务要求
PY-03 | 吞掉 CancelledError | 宽异常捕获与 finally | 等待 I/O 时取消父任务 | 清理结束后取消能向上传播
PY-04 | 超时清理超预算 | wait_for 与协程释放逻辑 | 让取消清理慢于外层期限 | 分别记录超时触发与真正退出
PY-05 | shield 孤儿 | 屏蔽取消的任务持有人 | 父任务取消后关闭应用 | 受保护工作有归属、期限和终态
PY-06 | 循环线程阻塞 | async def 中同步 I/O | 并发慢操作与短心跳 | 心跳尾延迟在预算内
PY-07 | 队列计数失衡 | get 后 task_done 位置 | 处理过程中抛错或取消 | join 不永久等待，也不提前完成
PY-08 | 满队列死等 | maxsize 与生产者关闭顺序 | 消费者提前退出后继续 put | 生产者可退出，未交付项可对账
PY-09 | 信号量超发 | acquire 取消与 release 配对 | 在排队和获得许可后分别取消 | 后续并发上限不变
PY-10 | 跨循环共享 | 模块级客户端和同步原语 | 重建事件循环后重新进入 | 无绑定旧循环的 Future
PY-11 | 上下文污染 | ContextVar token 与 reset | 两个租户交错并走异常分支 | 子任务只看到预期上下文

## 执行器与进程

[concurrent.futures](https://docs.python.org/3/library/concurrent.futures.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
PY-12 | 线程池自等待 | worker 内部调用同池 Future.result | 所有槽位同时提交并等待子任务 | 队列推进或可控超时
PY-13 | 取消未停底层线程 | to_thread 的 I/O 期限 | 取消外层再放行工作线程 | 不会发生未授权的晚到写
PY-14 | 进程池不可序列化 | 闭包参数与启动方式 | 在 spawn 模式重新运行 | 错误在提交链路可观察
PY-15 | 任务预取膨胀 | map 输入规模和版本支持的缓冲参数 | 慢消费者读取大迭代器 | 在途对象有上限
PY-16 | 退出等待 | shutdown 的 wait 与 cancel_futures | 停机时混合排队与已运行任务 | 分别对账，进程按时退出

## 分配与泄漏

[tracemalloc](https://docs.python.org/3/library/tracemalloc.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
PY-17 | 异常对象保留 | 异常历史与 traceback 引用 | 相同失败场景多轮回收 | 对应分配栈低水位受控
PY-18 | 缓存键无界 | 缓存条目数和快照差分 | 固定热集后切换高基数输入 | 存活对象数与预算一致
PY-19 | 原生内存误判 | RSS 与 tracemalloc 同窗记录 | 重复压缩或解析大块数据 | 未追踪增长另查原生分配
PY-20 | 监控自污染 | 采样历史、快照对象和日志缓冲 | 固定负载对照只运行采样器 | 能说明采样本身的保留成本
