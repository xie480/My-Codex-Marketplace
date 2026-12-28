# NGINX 代理

核对实际生效的 location、模块与版本，托管网关需先证明采用相同代理语义。

## 检查与复验

[ngx_http_proxy_module.html](https://nginx.org/en/docs/http/ngx_http_proxy_module.html) · [ngx_http_upstream_module.html](https://nginx.org/en/docs/http/ngx_http_upstream_module.html) · [ngx_http_limit_req_module.html](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
NG-01 | 写请求切上游 | proxy_next_upstream 与应用提交日志 | 提交后断回包，核对上游尝试数 | 不重复产生业务效果 | 一次客户端调用可有多次尝试
NG-02 | 读超时误设 | proxy_read_timeout 与分块时间 | 让每块都在超时内但整体很慢 | 总时限由明确责任方控制 | 间隔上限不是请求总时限
NG-03 | 慢上传占槽 | proxy_request_buffering 和临时文件增长 | 并发限速上传再取消 | 磁盘及上游连接及时回落 | 禁用缓冲会把慢速传给上游
NG-04 | 流响应滞留 | proxy_buffering 与首块时刻 | 后端定期小块输出 | 客户端按承诺逐块可见 | 源站 flush 不证明代理转发
NG-05 | 上游连接超额 | worker 数与 upstream keepalive | 多 worker 同时突发 | 总连接峰值在后端预算内 | 空闲缓存数不限制活跃数
NG-06 | 共享限流误伤 | limit_req_zone 键与代理转发地址 | 两个合成用户共用出口 | 隔离粒度匹配业务 | 同 IP 不能直接等同同一用户

## 并发边界与故障恢复

区分开源版和商业模块，记录 nginx -V、有效 location 与各跳协议，配置样本去除敏感值。

[ngx_http_core_module.html](https://nginx.org/en/docs/http/ngx_http_core_module.html) · [ngx_core_module.html](https://nginx.org/en/docs/ngx_core_module.html) · [ngx_http_proxy_module.html](https://nginx.org/en/docs/http/ngx_http_proxy_module.html) · [ngx_http_upstream_module.html](https://nginx.org/en/docs/http/ngx_http_upstream_module.html) · [ngx_http_limit_req_module.html](https://nginx.org/en/docs/http/ngx_http_limit_req_module.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
NG-07 | 工作连接预算漏算 | worker_connections、文件描述符和上下游连接 | 固定客户端数逐步延长上游耗时 | 核算双侧连接与拒绝拐点 | 连接上限不能直接当请求并发
NG-08 | 缓存锁等待超时 | proxy_cache_lock_timeout 与源站调用数 | 冷键填充慢于等待阈值 | 核算旁路请求与源站可承受峰值 | 开启锁不保证单次回源
NG-09 | 缓存过期集中更新 | background_update 与 use_stale updating | 热点键同时到期并延迟新响应 | 核对旧值年龄和更新完成时间 | 强一致路径不得默认允许陈旧
NG-10 | 响应临时文件积压 | proxy_temp_path、缓冲区与磁盘占用 | 慢读大响应后中途断开 | 峰值空间受控且临时文件回收 | 关闭缓冲可能增加上游占用
NG-11 | 客户端断开后残留 | proxy_ignore_client_abort 和上游活跃请求 | 请求进入慢处理后断开下游 | 追踪上游连接与业务完成分别何时结束 | 关闭代理连接不撤销提交
NG-12 | 多进程上游状态分裂 | upstream zone 与各 worker 的失败计数 | 单后端短暂失效后跨 worker 请求 | 统计摘除与恢复窗口 | 单服务器组对失败参数有特殊规则
