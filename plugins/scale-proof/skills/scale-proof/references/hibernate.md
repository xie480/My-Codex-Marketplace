# Hibernate ORM

以 ORM 6.6 有状态 Session 为准，StatelessSession 不套用持久化上下文规则。

## 检查与复验

[Session.java](https://github.com/hibernate/hibernate-orm/blob/6.6/hibernate-core/src/main/java/org/hibernate/Session.java) · [Batching.adoc](https://github.com/hibernate/hibernate-orm/blob/6.6/documentation/src/main/asciidoc/userguide/chapters/batch/Batching.adoc)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
HB-01 | 跨任务复用 | Session 归属与 EntityManager 代理 | 并行修改两个实体后清理 | 上下文隔离，刷新集合正确 | 代理单例不说明目标共享
HB-02 | 乐观冲突迟报 | Version 与 flush 时点 | 两事务基于同一旧实体更新 | 失败事务不发送成功通知 | setter 返回不代表数据库接受
HB-03 | 一级缓存掩盖变化 | find 返回身份和刷新策略 | 外部提交后再次查找 | 按隔离要求重载或保留快照 | 相同引用不能证明二级缓存命中
HB-04 | 懒加载放大 | 关联访问与查询计数 | 将列表扩大十倍再序列化 | 往返与行数在预算内 | 强制全量 join 可能扩大结果集
HB-05 | 批量 DML 脱节 | 批更新后的受管实体状态 | 批改后再修改旧实例并刷新 | 新值不被过期状态覆盖 | 批更新不会自动刷新全部对象
HB-06 | 长事务堆保留 | 持久化上下文实体数与 flush/clear | 持续分批插入并记录存活集 | 实体保留有界且数据齐全 | 只 flush 不会解除引用

## 并发边界与故障恢复

Hibernate ORM 6.6，先核对实体映射和数据库方言。二级缓存与批抓取项只针对已启用路径。

[Fetching.adoc](https://github.com/hibernate/hibernate-orm/blob/6.6/documentation/src/main/asciidoc/userguide/chapters/fetching/Fetching.adoc) · [Caching.adoc](https://github.com/hibernate/hibernate-orm/blob/6.6/documentation/src/main/asciidoc/userguide/chapters/caching/Caching.adoc) · [Flushing.adoc](https://github.com/hibernate/hibernate-orm/blob/6.6/documentation/src/main/asciidoc/userguide/chapters/flushing/Flushing.adoc) · [Session.java](https://github.com/hibernate/hibernate-orm/blob/6.6/hibernate-core/src/main/java/org/hibernate/Session.java) · [Batching.adoc](https://github.com/hibernate/hibernate-orm/blob/6.6/documentation/src/main/asciidoc/userguide/chapters/batch/Batching.adoc)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
HB-07 | 自增打断批写 | IDENTITY、JDBC 批计数与往返 | 同批实体比较实发 INSERT 次数 | 按实测往返评估批量收益 | 配置 batch_size 不保证组批
HB-08 | 自动刷写提前争锁 | FlushMode 与重叠查询空间 | 修改实体后执行相关查询再等待 | 定位首次 DML 与锁持有窗口 | commit 前也可能已发 SQL
HB-09 | 分页拉取集合爆量 | join fetch、分页警告和 JDBC 行数 | 固定页长扩大子集合基数 | 核对内存分页与父实体边界 | 单值关联无相同乘积
HB-10 | 二级缓存外部写陈旧 | 缓存策略、region 命中与版本 | 绕过 ORM 更新后换会话读取 | 在承诺时间内失效或显式驱逐 | 清空一级缓存不能证明二级一致
HB-11 | 异常后复用会话 | flush 异常和 Session 生命周期 | 制造约束冲突后再提交独立事务 | 失败单元回滚并隔离其实体状态 | 清除异常标志不足以恢复对象图
HB-12 | 孤儿移除误删 | orphanRemoval、关联维护端与 DELETE | 两个请求分别编辑同一集合的不同元素 | 核对合并后的目标集合和删除行 | 独占子实体真实移除应删除
