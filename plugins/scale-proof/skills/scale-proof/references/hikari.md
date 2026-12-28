# HikariCP

限 JDBC 池，跨实例总预算须结合数据库连接上限和保留管理连接。

## 检查与复验

[HikariCP](https://github.com/brettwooldridge/HikariCP) · [About-Pool-Sizing](https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
HP-01 | 扩容放大 | maximumPoolSize 与滚动期间副本峰值 | 按新旧实例重叠计算再隔离复验 | 总借用不耗尽数据库余量 | 单实例空闲不证明全局安全
HP-02 | 获取期限错位 | connectionTimeout 与剩余请求预算 | 占满池后取消短请求 | 无过期请求继续取连接 | 获取超时不是 SQL 超时
HP-03 | 失效连接再用 | maxLifetime 与代理空闲时间 | 空闲跨代理期限再借用 | 陈旧连接及时淘汰 | 使用中的连接不会因寿命到点立即终止
HP-04 | 保活无效 | keepaliveTime 和实际空闲段 | 比较空闲与长借用连接 | 保活范围与网络限制相符 | 空闲保活不能救长事务
HP-05 | 泄漏误报 | leakDetectionThreshold 与借还时间线 | 慢查询最终正常关闭 | 区分迟还和永久丢失 | 单条告警不能定泄漏
HP-06 | 池底收缩不符 | minimumIdle 与 idleTimeout | 突发后等待清理周期 | 连接数降至配置允许范围 | 固定大小池不必缩到零

## 并发边界与故障恢复

以 HikariCP 的 JDBC 池为范围，先记录驱动超时支持、连接上限和实际池配置。

[Rapid-Recovery](https://github.com/brettwooldridge/HikariCP/wiki/Rapid-Recovery) · [HikariCP](https://github.com/brettwooldridge/HikariCP) · [About-Pool-Sizing](https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
HP-07 | 嵌套借用自锁 | 每线程同时持有数与 pending | 所有线程持外层连接再申请内层 | 超时可退且无永久互等 | 同事务复用一连接另算
HP-08 | 启动期间依赖不可达 | initializationFailTimeout 与首次借用 | 先延迟数据库可用再恢复 | 就绪和首次业务成功时刻符合约定 | 池对象构造成功不保证已连接
HP-09 | 读挂起长期占用 | 驱动 socketTimeout 和 active | 本地代理暂停已借连接的响应 | 请求取消后连接在预算内释放 | connectionTimeout 只约束借用
HP-10 | 事务隔离级别泄漏 | SQL SET 与 JDBC setTransactionIsolation | 单连接池更改级别后归还再借 | 下一租户读到期望隔离级别 | 池未必感知直接 SQL 修改
HP-11 | 寿命到期仍在用 | maxLifetime 与借还时刻 | 持有连接跨越寿命再归还 | 在用操作与归还后替换各自可追溯 | 寿命不是查询超时
HP-12 | 校验预算失配 | validationTimeout 与驱动 isValid | 使空闲连接失联后同时借用 | 剔除坏连接后等待回落 | TCP 建连成功不能证明校验完成
