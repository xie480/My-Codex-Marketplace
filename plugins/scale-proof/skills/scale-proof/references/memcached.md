# Memcached

面向经典文本协议，先核对客户端哈希环与 CAS 是否启用，不能套 Redis 持久化模型。

## 检查与复验

[basic](https://docs.memcached.org/protocols/basic/) · [performance](https://docs.memcached.org/serverguide/performance/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
MC-01 | 过期值变绝对时间 | set 的 exptime 单位 | 分别传 30 天和 31 天秒数 | 到期时间符合业务 | 超过 30 天按时间戳解释
MC-02 | CAS 冲突丢更新 | gets 标记与 EXISTS 返回 | 双读后先后 cas | 失败方重取值并重算 | 无条件 set 不保留并发修改
MC-03 | 计数器初值竞争 | incr 未命中后的 add 分支 | 多个客户端同时首次计数 | 成功事件与最终增量一致 | incr 不自动建键
MC-04 | 无回复写误判 | noreply 与失败观测 | 临界大小写后立即验证 | 关键写有可核对结果 | 没有异常并非已存储
MC-05 | 热点 slab 淘汰 | 分尺寸 evictions 与命中率 | 固定键数改变对象尺寸分布 | 热点回源仍在预算内 | 总内存有余不代表该尺寸有空位
MC-06 | 连接挤压 | listen_disabled_num 与连接复用 | 突发建连后恢复常态 | 新连接恢复且计数停止增长 | 复用连接仍可读不能证明接入健康

## 并发边界与故障恢复

先区分传统文本协议和 1.6 系列支持的 Meta 命令，检查客户端是否暴露响应标记。

[meta](https://docs.memcached.org/protocols/meta/) · [maintenance](https://docs.memcached.org/serverguide/maintenance/) · [basic](https://docs.memcached.org/protocols/basic/) · [performance](https://docs.memcached.org/serverguide/performance/)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
MC-07 | 多键读取拖尾 | 分片映射、各节点 get 耗时 | 延迟一节点再发跨节点批读 | 慢片超时与正常未命中分开计数 | 单节点压测无法体现扇出
MC-08 | 大值写失败 | item_size_max 和客户端 set 回执 | 在限制上下写同键后回读 | 失败不发布成功标志且回源受控 | 压缩后字节数可能不同
MC-09 | 节点摘除回源洪峰 | 客户端哈希环和 miss 按节点分布 | 合成环移除一节点后再加入 | 统计重映射比例与后端峰值 | 服务端不自动复制其他节点
MC-10 | Meta 未命中重建者退出 | mg N 与 W/Z 标记、临时键 TTL | 赢家取得重建权后退出 | 过期后可重新选出重建者 | 临时键命中不代表已有业务值
MC-11 | 提前刷新竞争 | mg R 和剩余 TTL | 在刷新窗口并行读取同键 | 同代赢家数量及旧值服务符合约定 | 传统 get 无此选举
MC-12 | 陈旧回填覆盖 | md I 后的 CAS 令牌与 stale 标记 | 旧加载在失效后完成 | 旧令牌不能覆盖较新版本 | 允许短期返回陈旧值需另定上限
