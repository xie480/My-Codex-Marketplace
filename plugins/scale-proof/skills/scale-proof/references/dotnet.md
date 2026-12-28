# C# 与 .NET

按目标框架和 ASP.NET Core 宿主复核，区分线程池与 HttpClient 处理器生命周期。

## 检查与复验

[best-practices](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/best-practices) · [httpclient-guidelines](https://learn.microsoft.com/en-us/dotnet/fundamentals/networking/http/httpclient-guidelines) · [channels](https://learn.microsoft.com/en-us/dotnet/core/extensions/channels)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
NET-01 | 同步等待枯竭 | Result、Wait 与线程池队列 | 延迟异步依赖并发请求 | 工作线程可继续推进 | CPU 低也会饥饿
NET-02 | 请求结束后访问上下文 | 后台委托捕获 HttpContext | 响应后再执行任务 | 仅使用提前复制的必要数据 | 引用仍存在不保证请求有效
NET-03 | 瞬态客户端耗端口 | HttpMessageHandler 实际复用 | 重复短请求记录连接和端口 | 连接按配置复用 | 工厂新建客户端不等于新建池
NET-04 | 地址变化后粘旧连接 | PooledConnectionLifetime 与 DNS | 测试域名切到新后端 | 按期重建连接并命中新地址 | DNS TTL 不强制关闭长连接
NET-05 | Channel 静默丢弃 | BoundedChannelFullMode 与序号 | 慢消费者下写满通道 | 丢弃策略有可核对计数 | 写入成功也可能淘汰旧项
NET-06 | 作用域过早销毁 | 后台任务与 scoped 服务释放点 | 请求返回后继续数据库操作 | 后台持有独立有效作用域 | 延迟执行不延长请求作用域

## 并发边界与故障恢复

以 ASP.NET Core、EF Core 和 Generic Host 为例。核对服务生命周期、运行时主版本与取消令牌传播。

[dbcontext-configuration](https://learn.microsoft.com/en-us/ef/core/dbcontext-configuration/) · [hosted-services](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/host/hosted-services) · [best-practices](https://learn.microsoft.com/en-us/aspnet/core/fundamentals/best-practices) · [httpclient-guidelines](https://learn.microsoft.com/en-us/dotnet/fundamentals/networking/http/httpclient-guidelines) · [channels](https://learn.microsoft.com/en-us/dotnet/core/extensions/channels)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
NET-07 | DbContext 并行复用 | 上下文实例 ID 和未完成查询 | 同一作用域内同时启动两次查询 | 独立工作单元隔离或顺序等待 | 异步 API 不意味着上下文线程安全
NET-08 | 后台服务捕获短作用域 | BackgroundService 构造参数与作用域释放记录 | 重复处理不同租户并主动停机 | 每批服务按预期释放且数据隔离 | 单例宿主不会自动为每轮建作用域
NET-09 | 定时回调重叠 | Timer 周期及同时执行计数 | 令回调耗时超过一个周期 | 并发上限或跳过策略符合约定 | 固定触发不保证等上次完成
NET-10 | 优雅退出超时 | StopAsync、停止令牌与未确认队列 | 处理中发停止并延迟一个依赖 | 完成或保留可重放进度 | 进程异常退出不保证执行停止钩子
NET-11 | 请求取消仍查询 | RequestAborted 传递至数据库或下游的位置 | 终止慢请求后统计剩余命令 | 可取消操作在预算内释放 | 驱动可能不响应令牌
NET-12 | 大型缓冲引发全堆回收 | 分配跟踪、LOH 与 Gen2 暂停 | 并发传输同量数据，对照流式和整包缓存 | 比较分配峰值与 P99 同窗变化 | 进程工作集未下降不能单独证明泄漏
