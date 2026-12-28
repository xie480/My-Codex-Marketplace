# MyBatis

区分 MyBatis 3 原生 SqlSession 与 Spring 管理的 SqlSessionTemplate，插件生成的 SQL 单独复核。

## 检查与复验

[java-api.html](https://mybatis.org/mybatis-3/java-api.html) · [sqlmap-xml.html](https://mybatis.org/mybatis-3/sqlmap-xml.html) · [sqlsession.html](https://mybatis.org/spring/sqlsession.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
MB-01 | 跨线程共享会话 | 字段注入的真实类型和生命周期 | 两线程交错查询与回滚 | 执行上下文互不污染 | 共享线程安全代理并非共享原生会话
MB-02 | 本地缓存旧读 | localCacheScope 与实际 SQL 次数 | 第二连接更新后原会话复读 | 符合约定的新鲜度 | 事务快照旧读不一定来自缓存
MB-03 | 映射空间失效遗漏 | cache-ref 与跨 mapper 更新 | 同表从不同 namespace 读写 | 提交后相关缓存按期更新 | 清空当前空间未覆盖其他空间
MB-04 | 批执行假成功 | ExecutorType.BATCH 与 flushStatements 结果 | 中间记录触发约束 | 刷新及提交后才判成功 | 调用返回不是最终行数
MB-05 | 动态更新丢条件 | BoundSql 中版本条件和影响行数 | 传空版本再并发更新 | 缺版本被拒或有等价保护 | 只看 XML 静态文本不足
MB-06 | 游标撑满池 | Cursor 与事务关闭路径 | 慢遍历中途异常 | 游标关闭且池恢复 | 懒读取不等于无资源占用

## 并发边界与故障恢复

MyBatis 3.5 系列，区分原生 SqlSession 和 Spring 管理的代理。按驱动确认批量键与流式读取语义。

[configuration.html](https://mybatis.org/mybatis-3/configuration.html) · [transactions.html](https://mybatis.org/spring/transactions.html) · [java-api.html](https://mybatis.org/mybatis-3/java-api.html) · [sqlmap-xml.html](https://mybatis.org/mybatis-3/sqlmap-xml.html) · [sqlsession.html](https://mybatis.org/spring/sqlsession.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
MB-07 | 事务管理器选错库 | SqlSessionFactory 与事务管理器 DataSource | 跨两个 mapper 写后抛错 | 目标事务内两次写一同撤销 | 不同数据源不能默认原子
MB-08 | 事务外逐次提交 | Spring 事务激活状态及连接提交日志 | 从非事务入口调用两个写方法，令后者失败 | 首笔可见性符合业务承诺 | 代理会话线程安全不提供事务
MB-09 | 嵌套查询扇出 | association 的 select 与实际 SQL 计数 | 分别访问一页中少量和全部关联 | 查询数和占池时长随访问量可解释 | 一级缓存可能合并同键
MB-10 | 联表折叠错误 | resultMap 中父子 id 与有序声明 | 打乱含相同显示名的父子记录 | 实体数及关联集合逐键一致 | SQL 行数不等于实体数
MB-11 | 批量主键错配 | useGeneratedKeys、keyProperty 和参数顺序 | 批插携带合成业务键并逐条回查 | 回填主键与业务键一一对应 | 驱动不一定支持完整回填
MB-12 | 空集合扩大写集 | foreach、where 输出与实际绑定值 | 分别提交空列表和 null | 无目标时拒绝写或影响零行 | 可选查询条件允许全量须单列
