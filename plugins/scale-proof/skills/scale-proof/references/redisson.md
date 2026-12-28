# Redisson

只查使用 Redisson 同步器的调用路径，核对版本和具体锁实现，底层复制另查 Redis。

## 检查与复验

[locks-and-synchronizers](https://redisson.pro/docs/data-and-services/locks-and-synchronizers/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
RS-01 | 固定租期误用 | lock 的 leaseTime 与耗时分布 | 任务暂停超过显式租期 | 后继写入后旧写被资源拒绝 | 显式租期不等于自动续约
RS-02 | 看门狗失效 | lockWatchdogTimeout 与客户端生命周期 | 关闭持锁客户端后再竞争 | 锁按期释放，恢复者不越权 | 服务端仍活不代表客户端续租
RS-03 | 跨线程释放 | 异步获取与 unlock 的线程标识 | 切换执行器完成回调 | 所有者一致且异常可见 | isLocked 不代表当前线程持有
RS-04 | 重入次数失衡 | 递归获取与 finally 次数 | 内层早退并抛错 | 最外层结束后其他线程可获取 | 一次释放未必解除多次持有
RS-05 | 公平锁队首退出 | FairLock 等待顺序和取消超时 | 撤掉队首等待者 | 后续在预算内推进 | 公平不承诺无等待
RS-06 | 围栏令牌未落地 | RFencedLock 版本及资源比较条件 | 让旧令牌最后提交 | 资源端拒绝较旧令牌 | 仅取令牌不构成保护

## 并发边界与故障恢复

核对 Redisson 版本、部署模式和对象类型。许可、信号量及 MapCache 规则只在对应 API 生效时使用。

[collections](https://redisson.pro/docs/data-and-services/collections/) · [configuration](https://redisson.pro/docs/configuration/) · [locks-and-synchronizers](https://redisson.pro/docs/data-and-services/locks-and-synchronizers/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
RS-07 | 普通信号量令牌丢失 | RSemaphore 领取与 finally | 持有者异常退出后比较可用量 | 有可审计的容量恢复策略 | 普通许可没有自动租期
RS-08 | 过期许可误归还 | RPermitExpirableSemaphore 的 permitId | 等待过期再由旧持有者释放 | 新持有者额度不被增加 | 业务工作可能仍在执行
RS-09 | 闭锁代际错位 | RCountDownLatch.trySetCount 返回值 | 前一轮尚未归零时启动下一轮 | 两轮完成条件相互隔离 | 初始化失败不能当重置成功
RS-10 | 读锁升级卡住 | RReadWriteLock 的持锁线程及超时 | 两读者同时尝试写入 | 有界退出且重新获取后复查版本 | 写后降级是另一方向
RS-11 | 脚本过期清理落后 | RMapCache 到期分布与实际键空间 | 集中到期后分别观察读取和内存 | 逻辑不可见与物理回收分开验收 | 原生字段过期实现另测
RS-12 | 订阅池饱和 | subscriptionConnectionPoolSize 与订阅数 | 大量独立锁竞争后释放 | 通知及时且订阅回收 | 普通命令池空闲不代表可订阅
