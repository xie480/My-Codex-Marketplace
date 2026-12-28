# gRPC

按实际语言实现核对 deadline 传播、服务配置及流式方法，传输层另查 HTTP/2。

## 检查与复验

[deadlines](https://grpc.io/docs/guides/deadlines/) · [flow-control](https://grpc.io/docs/guides/flow-control/) · [retry](https://grpc.io/docs/guides/retry/) · [performance](https://grpc.io/docs/guides/performance/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
GR-01 | 截止期限重置 | 下游调用的剩余 deadline | 首跳耗掉多数预算后调用第二跳 | 子调用不超过剩余预算 | 统一固定超时仍会逐跳累积
GR-02 | 取消未停止工作 | 服务 context 与后台计算退出点 | 客户端主动取消大查询 | 服务端计算和借用资源按期停止 | RPC 结束不等于业务完成
GR-03 | 响应头后的重试 | 重试策略与首部接收时间 | 分别在首部前后断开 | 尝试数符合提交边界 | 可重试状态也不保证自动重放
GR-04 | 双向流互等 | 读循环与写窗口 | 双方只写大消息后再读 | 持续取得双向进度 | 小消息不阻塞不能排除死等
GR-05 | 慢接收者 | 应用发送队列与流控回调 | 暂停接收再恢复 | 队列有界且无消息丢失 | write 返回不代表对端处理
GR-06 | 通道并发饱和 | 活动流上限与排队时间 | 长流占满后测短 RPC | 短调用按期完成或明确拒绝 | 后端 CPU 低不代表无客户端排队

## 并发边界与故障恢复

区分语言实现、负载均衡策略和代理支持。只在已协商的健康检查、保活与重试能力上判定。

[keepalive](https://grpc.io/docs/guides/keepalive/) · [wait-for-ready](https://grpc.io/docs/guides/wait-for-ready/) · [graceful-stop](https://grpc.io/docs/guides/graceful-stop/) · [health-checking](https://grpc.io/docs/guides/health-checking/) · [deadlines](https://grpc.io/docs/guides/deadlines/) · [flow-control](https://grpc.io/docs/guides/flow-control/) · [retry](https://grpc.io/docs/guides/retry/) · [performance](https://grpc.io/docs/guides/performance/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
GR-07 | 等待就绪积压 | waitForReady、连接状态与剩余 deadline | 短暂断开后同时恢复一批调用 | 已过期任务不再写入，排队峰值可控 | 默认快速失败路径另测
GR-08 | 健康状态不传播 | Watch 服务名和子通道状态 | 单实例切至 NOT_SERVING 后恢复 | 路由摘除和重新送流符合预期 | 部分策略不启用健康检查
GR-09 | 保活频率不兼容 | PING 间隔与 GOAWAY 调试原因 | 在测试端协商不同保活策略 | 无持续断连重建循环 | 保活成功不证明业务健康
GR-10 | 停机流未排空 | graceful stop、活跃 RPC 和强停时限 | 保留长流并发起滚动退出 | 既有调用可收尾或按期限终止 | 无限流不应无限拖住退出
GR-11 | 大请求越过重试缓冲 | 单 RPC 缓冲配置与尝试次数 | 在阈值两侧断开首个尝试 | 超出可重放范围时调用方识别失败 | 配置重试策略不保证实际重放
GR-12 | 失败码扩大重试 | service config 和服务端尝试序列 | 分别返回业务拒绝与暂态不可用 | 仅约定状态在总预算内重试 | 透明重试可能不经过业务处理器
