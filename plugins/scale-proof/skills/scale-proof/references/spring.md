# Spring Framework · 代理、事务与异步边界

先分命令式事务和响应式事务，再看实际代理、线程、事务管理器、调度器与连接池。通过测试容器中的真实 Bean 调用观察边界，避免只测手工 new 的对象。

## 声明式事务

[tx-propagation](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/tx-propagation.html) · [annotations](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
SP-01 | 自身调用绕过代理 | 同 Bean 直接调用带事务方法 | 代理入口与内部入口分别写后抛错 | 回滚行为与真实调用边界一致
SP-02 | 代理方法不可拦截 | 代理类型、方法可见性和 final | 从实际注入接口触发 | 事务确实激活，不能只看注解
SP-03 | 受检异常未回滚 | rollbackFor 与全局回滚策略 | 抛出实际业务受检异常 | 部分写入符合约定
SP-04 | 异常被吞 | catch 后返回成功 | 内层标记 rollback-only | 外层不会错误确认业务已提交
SP-05 | 加入已有事务 | REQUIRED、隔离级别与验证开关 | 内层请求更强隔离 | 按实际生效隔离复验，冲突可观察
SP-06 | 新事务耗尽连接 | REQUIRES_NEW 与池剩余容量 | 外层同时占满连接再进入内层 | 获取等待有界，外层能退出
SP-07 | 独立提交意外保留 | 新事务提交与外层回滚 | 内层成功后制造外层异常 | 独立记录保留符合业务意图
SP-08 | 嵌套保存点 | NESTED 与实际驱动支持 | 内层部分写入失败 | 回滚到保存点且外层终态正确
SP-09 | 数据源选错 | 事务管理器限定名和路由切换 | 双数据源路径中断第二步 | 未受管资源有补偿与对账
SP-10 | 异步跨线程 | 线程事务上下文和异步调用点 | 异步读取尚未提交数据 | 没有依赖未承诺的上下文传播

## 任务执行

[scheduling](https://docs.spring.io/spring-framework/reference/integration/scheduling.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
SP-11 | 异步方法自身调用 | Async 代理与线程名 | 从同类和外部 Bean 分别触发 | 按预期线程执行，关键请求不被拖住
SP-12 | 无返回值异常 | AsyncUncaughtExceptionHandler | 异步写操作抛错 | 异常可关联事件并可追踪补偿
SP-13 | 执行器误选 | 限定名和默认执行器 | 阻塞批任务再发通知 | 不同业务池隔离有效
SP-14 | 定时执行重叠 | fixedDelay、fixedRate 及重复触发器 | 任务耗时跨越调度周期 | 并发与补跑策略符合约定
SP-15 | 多实例重复调度 | 实例数与全局任务唯一键 | 两个实例同时到达调度点 | 业务副作用满足唯一性
SP-16 | 停机窗口 | 调度器停接与执行器排空 | 排队时关闭上下文 | 任务无静默丢失

## 事务事件

[event](https://docs.spring.io/spring-framework/reference/data-access/transaction/event.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
SP-17 | 无事务发布 | TransactionalEventListener 与 fallbackExecution | 事务内外各发同类事件 | 监听次数符合配置
SP-18 | 提交后再写 | AFTER_COMMIT 的持久化边界 | 监听器修改记录后独立连接查询 | 写入确实提交，不能只验证回调被调用
SP-19 | 回滚事件误发 | BEFORE_COMMIT 与 AFTER_ROLLBACK | 提交前失败并观察外部副作用 | 失败事务不产生不可逆成功通知
SP-20 | 进程退出缺口 | 提交和进程内监听之间的持久凭证 | 隔离进程在确认后重启 | 可从持久记录恢复遗漏事件
