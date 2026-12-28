# Elasticsearch · 写入、查询与资源

区分写入确认、实时 GET、搜索可见和副本恢复。按索引模板、分片配置、路由键和版本复核，先建立业务源与索引的对账方式。

## 写入竞争

[operation-bulk](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-bulk) · [optimistic-concurrency-control](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/optimistic-concurrency-control) · [indexing-speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
ES-01 | 批量部分失败 | Bulk 响应 errors 和 items | 混入非法映射值 | 定位每个失败项，成功项不盲重发
ES-02 | 自动 ID 重复 | 重试时文档标识生成路径 | 接收后丢回复再投 | 同业务事件无重复文档
ES-03 | 覆盖并发修改 | if_seq_no 与 if_primary_term | 读同版本后双写 | 旧条件冲突，不静默覆盖
ES-04 | 冲突重算 | retry_on_conflict 与更新脚本 | 同时递增和改状态 | 重算符合状态机，不重复外部副作用
ES-05 | 事件乱序 | 外部版本和删除标记保留 | 新版本后补旧事件 | 旧文档不复活
ES-06 | 跨路由找不到文档 | 写、读、删除的 routing | 用不同租户键回放更新 | 同一对象路由一致且可删除
ES-07 | 刷新语义 | refresh 参数及 refresh_interval | 写后立即 GET 和 search | 分别满足允许可见时限
ES-08 | 强刷新成本 | 单写强制刷新和段数 | 相同吞吐对照批量刷新 | 检索时延和合并负担在预算内

## 查询正确性

[paginate-search-results](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results) · [circuit-breaker-settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
ES-09 | 深分页资源放大 | from、size 与分片数 | 固定总量逐页深入 | 末页延迟及堆占用可控
ES-10 | 翻页漏重 | search_after 排序和唯一次序 | 同分值文档间插写 | 约定快照内 ID 集合一致
ES-11 | PIT 泄漏 | keep_alive、最新 ID 与关闭路径 | 导出中断多轮 | 上下文和旧段按期释放
ES-12 | 部分分片失败 | _shards.failed 与 timed_out | 隔离不可用分片再搜索 | 不完整结果不冒充全量
ES-13 | 总数误读 | hits.total.relation 与 track_total_hits | 查询超过精确统计阈值 | 下界与精确值正确区分
ES-14 | 高基数聚合 | 桶数、基数字段与 breaker | 逐步扩大唯一值 | 资源可控，拒绝有明确错误

## 吞吐与恢复

[indexing-speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed) · [circuit-breaker-settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
ES-15 | 写入拒绝 | 429、退避与并发批次数 | 逐级施压到许可上限 | 拒绝可见，退避后队列消退
ES-16 | 批量字节过大 | Bulk 大小和并发在途字节 | 少量超大文档对照小文档 | 峰值内存不超限
ES-17 | 热点分片 | 每分片 indexing、search 和 routing | 单键倾斜对比均匀分布 | 最热分片也达门槛
ES-18 | 合并与磁盘 | 段数、merge time、可用空间 | 持续更新删除再冷却 | 合并追平，写入未长期受阻
ES-19 | 熔断恢复 | breaker trips 与 JVM 实际堆 | 大查询被拒后发小查询 | 小查询可恢复，堆低水位回落
ES-20 | 索引切换 | 别名、双写与增量水位 | 重建期间并发写入和删除 | 切换前后源表与文档版本一致

## 复验示例

核对 ES-01 时在同批混合有效文档、类型错误和旧版本条件写。保存输入序号和响应 item 的一一映射，分别处理不可重试的映射错误、需要重读的冲突和可退避的拒绝。待业务可见窗口结束后按唯一 ID 对账，并单独比较实时 GET 与搜索结果。

[refresh-parameter](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/refresh-parameter) · [aliases](https://www.elastic.co/docs/manage-data/data-store/aliases)

## 边界与恢复复验

[zip-windows](https://www.elastic.co/guide/en/elasticsearch/reference/8.17/zip-windows.html) · [modules-discovery-bootstrap-cluster](https://www.elastic.co/guide/en/elasticsearch/reference/8.17/modules-discovery-bootstrap-cluster.html) · [cluster-health](https://www.elastic.co/guide/en/elasticsearch/reference/8.17/cluster-health.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
ES-21 | 首次引导重复配置 | cluster.initial_master_nodes 与持久 cluster_uuid | 全新组建后按正常重启流程恢复 | 恢复到原 UUID，无并立集群
ES-22 | 同名集群误连 | 节点列表、seed_hosts 与 transport.publish_address | 同时运行两组隔离实例并比对成员 | 仅预期节点加入，HTTP 可达不等于组网成功
ES-23 | 颜色误判 | 按索引核对 active_primary_shards 与 unassigned_shards | 单主单副本，等两份活跃再执行写 | 区分 yellow 与 green，写响应 successful 与设定一致
ES-24 | 主分片变更 | if_primary_term 与 if_seq_no 的组合 | 旧读取后由另一节点提交更新，再用旧条件写 | 收到版本冲突且本地偏好搜索都读到最新版本
ES-25 | 双节点容灾误判 | 实际投票配置与数据副本分开记录 | 只计算失去一节点后剩余票数再决定是否演练 | 不从两份数据拷贝推导还能选主
