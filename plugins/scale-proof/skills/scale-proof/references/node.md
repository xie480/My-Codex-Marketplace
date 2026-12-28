# Node.js · 服务端事件循环与 I/O

记录实际 Node 主版本、进程数、Worker 数、CPU 配额。用 perf_hooks 观测事件循环延迟和利用率，结合 CPU profile、下游耗时和池等待定位。

## 调度

[dont-block-the-event-loop](https://nodejs.org/en/learn/asynchronous-work/dont-block-the-event-loop) · [perf_hooks](https://nodejs.org/api/perf_hooks.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
ND-01 | 同步磁盘阻塞 | 请求路径 readFileSync | 慢盘对照轻量端点 | 轻请求尾延迟达标
ND-02 | 大 JSON 阻塞 | 解析和序列化时间 | 小包与授权上限包对比 | 事件循环延迟在预算内
ND-03 | CPU 密集计算 | 长同步调用栈 | 持续计算并采集 profile | 热点能解释开销，其他请求有进度
ND-04 | 线程池竞争 | 异步文件和压缩任务共享池 | 并行压缩时测文件读取 | 排队受限，负载后恢复
ND-05 | nextTick 饥饿 | 递归调度入口 | 插入计时器与 I/O 对照 | 不会长期推迟 I/O
ND-06 | 统计口径错误 | monitorEventLoopDelay 单位与 reset | 注入已知短暂停顿 | 纳秒换算正确且不混前一窗口

## 流与连接

[stream](https://nodejs.org/api/stream.html) · [http](https://nodejs.org/api/http.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
ND-07 | 忽略写背压 | write 返回值与 drain | 慢读端拉长输出 | 缓冲不无限增长
ND-08 | 流水线错误 | pipeline 的结束回调 | 中间转换抛错 | 上下游销毁且错误可见
ND-09 | 半途断开 | 请求关闭和下游 AbortSignal | 客户端断开下载 | 文件句柄与查询及时释放
ND-10 | 流对象复用 | 重复调用后的 listenerCount | 多次失败后重连 | 监听器数量恢复
ND-11 | 慢请求头 | headersTimeout 与代理期限 | 本地缓慢提交请求头 | 超时路径释放连接
ND-12 | 未消费响应 | ClientRequest 的响应体处理 | 连续返回非成功大包 | 连接能复用或关闭
ND-13 | 连接池饱和 | Agent maxSockets 与等待队列 | 限制后端并发再取消请求 | 排队有界，无废弃请求积压
ND-14 | 长连接停机 | server.close 与升级连接清单 | 持有流和升级连接再退出 | 完成排空或按期终止

## 工作线程与进程

[worker_threads](https://nodejs.org/api/worker_threads.html) · [perf_hooks](https://nodejs.org/api/perf_hooks.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
ND-15 | 每任务建线程 | Worker 创建频率和启动耗时 | 短任务突发 | 启动成本与线程总数有界
ND-16 | 跨线程复制 | postMessage 与 transferList | 大缓冲往返传递 | 内存可控，转移后不误用旧视图
ND-17 | 工作者退出 | error、exit 和任务登记表 | 执行中终止单个 Worker | 在途任务有终态，池可恢复
ND-18 | 共享缓冲竞争 | SharedArrayBuffer 与 Atomics | 两线程同步读改写 | 计数一致无死等
ND-19 | 定时器保活 | 句柄清理与 unref | 取消所有作业后自然退出 | 无意外后台句柄
ND-20 | 多进程隔离 | 进程内限流与缓存范围 | 同用户请求分配到不同进程 | 全局承诺不随实例增加被放大

## 复验示例

验证 ND-07 时用隔离慢读客户端分批读取，记录 writableLength、write 返回 false 的次数、drain 次数和 RSS。客户端中途关闭后检查生产源是否停止。对照一个正常读取的客户端，避免将下游慢读误判为事件循环阻塞。

[timers](https://nodejs.org/api/timers.html) · [process](https://nodejs.org/api/process.html)

## 边界与恢复复验

[async_context](https://nodejs.org/api/async_context.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
ND-21 | 异步上下文串用 | AsyncLocalStorage.run 与 enterWith 的调用点 | 同一事件源连续触发两个租户回调 | 后续监听器不继承上次错误的上下文
ND-22 | 自定义回调丢链 | AsyncResource 与回调实际调用线程 | 在自建任务池延迟触发回调 | 结果使用提交方的上下文，池复用不串用
ND-23 | 上下文保留大对象 | store 内引用请求、响应及缓存对象 | 创建长寿命定时任务后结束请求 | 定时器不长期持有每次请求正文
ND-24 | 回调快照重用 | bind 或 snapshot 捕获点与复用范围 | 跨请求复用同一包装函数 | 仅在明确跨边界关联时继承旧上下文
