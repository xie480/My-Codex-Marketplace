# Kubernetes 工作负载

按实际版本、控制器、cgroup 与自动扩缩配置复核，只有集群清单不代表正在部署。

## 检查与复验

[manage-resources-containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) · [pod-lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) · [horizontal-pod-autoscale](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
KUB-01 | CPU 节流长尾 | limits 与 throttled 时间 | 短峰期间对齐每容器尾延迟 | 能区分排队与配额停顿 | 平均 CPU 低不能排除短时节流
KUB-02 | 内存重启 | 容器限制、终止原因与工作集 | 隔离逐级扩数据后卸载 | 峰值可控且无意外重启 | 退出码 137 单独不能证明 OOM
KUB-03 | 就绪误放流 | readiness 与预热完成标记 | 冷启动时送首批合成流量 | 仅能服务时进入端点 | 进程可监听不代表业务可用
KUB-04 | 存活连锁重启 | liveness 的外部依赖 | 模拟下游短暂故障 | 可自愈进程不集体重启 | 下游不可用不等于本地死锁
KUB-05 | 终止丢在途 | preStop、端点状态与宽限期 | 长请求期间滚动替换 | 摘流后完成或明确移交 | 收到 TERM 不代表已有连接消失
KUB-06 | 扩容信号失真 | HPA 指标、requests 与就绪副本 | 分阶增加队列和 CPU 负载 | 扩容后实际积压回落 | 增加副本不一定解除外部瓶颈

## 并发边界与故障恢复

以 Deployment 工作负载为主，按集群小版本、控制器配置和节点配额复查事件。仅在隔离命名空间做资源实验。

[deployment](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) · [disruptions](https://kubernetes.io/docs/concepts/workloads/pods/disruptions/) · [node-pressure-eviction](https://kubernetes.io/docs/concepts/scheduling-eviction/node-pressure-eviction/) · [manage-resources-containers](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) · [pod-lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/) · [horizontal-pod-autoscale](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
KUB-07 | 滚动升级临时超额 | maxSurge、Terminating 副本和总 requests | 拖慢旧副本退出再更新 | 汇总新旧容器的实际峰值 | 终止中副本仍会占资源
KUB-08 | 扩容卡在调度 | Pending 事件和逐节点可分配资源 | 让单 Pod 请求超过剩余节点块再释放容量 | 从扩容决策量到真实 Ready 延迟 | 集群总空闲不能保证可放置
KUB-09 | 中断预算阻塞维护 | PDB disruptionsAllowed 与健康数 | 隔离环境演练单个自愿驱逐 | 副本恢复后维护能继续 | 非自愿节点故障不受同等保护
KUB-10 | 临时存储驱逐 | emptyDir、容器日志与 eviction reason | 有界增加文件量再轮转 | 分辨 Pod 限额与节点磁盘压力 | 内存型 emptyDir 计入内存
KUB-11 | 冷启动误杀 | startupProbe 阈值及启动耗时分布 | 仅放慢首次初始化 | 健康实例能启动，卡死实例能退出 | 就绪失败不会自动触发重启
KUB-12 | 发布停滞未告警 | progressDeadlineSeconds 和 Deployment Conditions | 隔离版本持续无法 Ready 后修复 | 停滞可发现，恢复后副本达到目标 | 超过期限不保证自动回滚
