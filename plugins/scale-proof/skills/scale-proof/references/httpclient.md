# OkHttp 客户端

以 OkHttp 5 调度器为例，区分同步 execute、异步 enqueue 与连接复用。

## 检查与复验

[Dispatcher.kt](https://github.com/square/okhttp/blob/master/okhttp/src/commonJvmAndroid/kotlin/okhttp3/Dispatcher.kt) · [ResponseBody.kt](https://github.com/square/okhttp/blob/master/okhttp/src/commonJvmAndroid/kotlin/okhttp3/ResponseBody.kt) · [Call.kt](https://github.com/square/okhttp/blob/master/okhttp/src/commonJvmAndroid/kotlin/okhttp3/Call.kt)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
OKH-01 | 异步队列超时 | Dispatcher 的 queuedCallsCount 与提交时刻 | 压满并发后发短期限任务 | 端到端预算含排队 | 传输耗时短不代表调用及时
OKH-02 | 单主机竞争 | maxRequestsPerHost 与目标域名 | 同域慢请求并测另一域 | 队列符合隔离目标 | 不同域名可指向同一后端
OKH-03 | 同步调用绕开限额 | execute 所在线程池峰值 | 同步异步混合升压 | 合计在途受控 | 异步调度限制不是全局上限
OKH-04 | 错误响应未关 | ResponseBody 在非成功分支的 close | 重复错误大包后正常请求 | 流与连接及时释放 | 只看成功路径不足
OKH-05 | 重复消费响应 | 拦截器与业务读取次序 | 日志读取后交给业务解析 | 业务拿到完整正文且内存有界 | 响应体是一次性资源
OKH-06 | 取消与提交竞态 | Call.cancel 与服务端流水 | 收到请求后取消再重试 | 业务结果可查询且唯一 | 取消传输不回滚服务端

## 并发边界与故障恢复

OkHttp 4/5，使用对应版本 EventListener 记录各次尝试，不保存请求正文或认证头。

[interceptors.md](https://github.com/square/okhttp/blob/master/docs/features/interceptors.md) · [events.md](https://github.com/square/okhttp/blob/master/docs/features/events.md) · [caching.md](https://github.com/square/okhttp/blob/master/docs/features/caching.md) · [Dispatcher.kt](https://github.com/square/okhttp/blob/master/okhttp/src/commonJvmAndroid/kotlin/okhttp3/Dispatcher.kt) · [ResponseBody.kt](https://github.com/square/okhttp/blob/master/okhttp/src/commonJvmAndroid/kotlin/okhttp3/ResponseBody.kt) · [Call.kt](https://github.com/square/okhttp/blob/master/okhttp/src/commonJvmAndroid/kotlin/okhttp3/Call.kt)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
OKH-07 | 重定向重复计数 | 应用与网络拦截器的触发次数 | 构造一次跳转和一次缓存命中 | 分开统计逻辑调用与网络交换 | 网络拦截器可能不执行
OKH-08 | 连接复用退化 | connectionAcquired、connectStart 与客户端构造点 | 短请求连续调用并对照共享客户端 | 按连接建立比例量化握手开销 | 跨地址不一定可复用
OKH-09 | 拦截器重复放行 | proceed 次数和前次响应关闭位置 | 首响应失败后在应用拦截器重试 | 前响应释放且写操作不重复 | 网络拦截器不能任意重复 proceed
OKH-10 | 认证刷新风暴 | 并发 401、刷新调用数与调度器队列 | 同批令牌失效并拖慢刷新 | 刷新有界且旧结果不覆盖新令牌 | 不同身份不能共用刷新结果
OKH-11 | 缓存条件命中计量 | cacheResponse、networkResponse 和响应码 | 缓存到期后返回 304 | 同时记录网络验证及正文复用 | 304 仍有网络往返
OKH-12 | 耗时阶段归因错位 | DNS、TLS、请求体和响应体事件 | 分别延迟解析与正文传输 | 各阶段耗时及调用总预算可对账 | 复用连接时缺少握手事件正常
