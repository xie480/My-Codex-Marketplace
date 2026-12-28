# Go · goroutine、同步与 I/O

记录 Go 工具链、go.mod 语义版本、GOMAXPROCS 与容器限制。适用时对隔离测试使用 go test -race，不能用带检测器的时延做发布基线。

## 内存模型

[mem](https://go.dev/ref/mem) · [race_detector](https://go.dev/doc/articles/race_detector)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
GO-01 | 共享 map 写入 | 读写路径锁范围 | 并发更新并遍历 | 无竞态报告且键值集合正确
GO-02 | 切片底层共享 | append 前容量与子切片边界 | 两个工作者向共享数组追加 | 结果互不覆盖
GO-03 | 循环变量捕获 | go.mod 版本、赋值与声明方式 | 延迟执行所有闭包 | 每项收到自己的值
GO-04 | 锁被复制 | 值接收者与结构体传参 | go vet 配合并发调用 | 同一状态受同一锁保护
GO-05 | 读锁升级 | RLock 后请求 Lock 的调用链 | 并发读者进入更新分支 | 无自等待，重取锁后重新检查
GO-06 | 多字段原子性 | 分离的 atomic 更新 | 切换配置时持续读快照 | 不观察混合版本
GO-07 | Once 初始化错误 | 失败结果和重试生命周期 | 首次加载失败再并发请求 | 无未初始化成功或永久挂起

## 流水线与取消

[pipelines](https://go.dev/blog/pipelines) · [context](https://pkg.go.dev/context)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
GO-08 | 发送者泄漏 | 下游提前返回后的 send | 仅读首项即取消 | 上游 goroutine 退出
GO-09 | 重复关闭通道 | 多发送者及 close 归属 | 多个生产者同时完成 | 没有重复 close 或关闭后发送
GO-10 | 关闭后忙循环 | 接收 ok 与 select 分支 | 关闭一个输入源保留另一路 | CPU 不空转，另一输入推进
GO-11 | WaitGroup 竞态 | Add 与启动、Wait 的先后 | 快速启动与立即等待 | 全部工作完成才返回
GO-12 | 扇出无限制 | 每记录创建 goroutine 的位置 | 扩大批次并阻塞下游 | 活跃数和内存受限
GO-13 | 取消断链 | context.Background 替换请求上下文 | 客户端提前断开 | 下游收到取消或有独立期限
GO-14 | 计时资源未释放 | WithTimeout 返回的 cancel | 长超时请求快速完成多轮 | 定时器和保留引用回落
GO-15 | 错误传播 | 并行阶段返回首错后的协同退出 | 一路失败另一路阻塞 | 错误送达且其他任务可收尾

## 网络与数据库

[http](https://pkg.go.dev/net/http) · [manage-connections](https://go.dev/doc/database/manage-connections)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
GO-16 | 响应体遗漏 | 非成功分支 Body.Close | 重复返回错误和大响应 | 文件描述符回落，复用符合策略
GO-17 | 慢连接 | Transport 与 Server 各阶段超时 | 延迟响应头或请求体 | 超时生效且任务结束
GO-18 | 请求对象复用 | Header、Body 与 Clone 范围 | 并发为不同租户加头 | 请求数据隔离
GO-19 | 事务交叉借用 | Tx 内混用 DB 与池上限 | 单连接运行嵌套查询 | 无自锁，事务语义一致
GO-20 | Rows 泄漏 | 提前退出与 Rows.Err | 中途取消并触发读取错误 | 连接归还且错误可见
GO-21 | 优雅关闭 | Shutdown、长连接与后台任务 | 有流式响应时停机 | 在截止前完成或明确终止

## 复验示例

验证 GO-08 时在只需首项的流水线中提前返回，取消父 context，等到约定截止再比较 goroutine 栈。若仍有工作者停在发送，沿栈查找发送分支能否同时响应 Done。用完整消费作为对照，重复多轮，避免把测试框架常驻 goroutine 算进泄漏。

[sync](https://pkg.go.dev/sync) · [loopvar-preview](https://go.dev/blog/loopvar-preview)

## 边界与恢复复验

[diagnostics](https://go.dev/doc/diagnostics)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
GO-22 | 调度挤压 | 运行队列、GOMAXPROCS 和调度延时 | CPU 密集协程与短任务同时运行 | 区分 runnable 等待和系统调用阻塞
GO-23 | 互斥热点 | mutex profile 与持锁调用栈 | 同键写与多键分散写对照 | 热点能关联具体临界区，采样开销另计
GO-24 | 通道阻塞归因 | block profile 与 goroutine 栈 | 分别放慢生产者和消费者 | 能区分发送阻塞与接收等待，不把正常闲置报死锁
GO-25 | 分配速率误判 | alloc_space 与 inuse_space | 多轮同负载后收集同条件堆剖析 | 累计分配增长与存活堆增长分开评估
