# Server-Sent Events

仅适用 text/event-stream，区分原生 EventSource 和 fetch 自行解析。

## 检查与复验

[server-sent-events.html](https://html.spec.whatwg.org/multipage/server-sent-events.html) · [Using_server-sent_events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
SSE-01 | 事件未终止 | 双换行与服务端 flush 时刻 | 拆开最后空行分批发送 | 完整事件才派发 | 传输分块不是事件边界
SSE-02 | 多行正文破坏 | data 行拼接和 UTF-8 解码 | 跨块切分多字节字符 | 还原正文和换行 | 逐块独立解析可能截断
SSE-03 | 续传边界 | id 与 Last-Event-ID | 收到事件后断开并重连 | 下一条连续或显式去重 | 自动重连不自带持久历史
SSE-04 | 游标重置 | 空 id 行与下次请求头 | 发送空标识后再断开 | 不沿用错误旧游标 | 缺少 id 与空 id 不同
SSE-05 | 代理缓冲心跳 | 注释行与逐跳读取时间 | 只发送注释再发正文 | 连接存活且正文按时可见 | 注释不触发业务 message
SSE-06 | 永久结束重连 | 204 与客户端 close 生命周期 | 服务明确结束订阅 | 不再建立连接 | 普通 EOF 可能触发重连

## 并发边界与故障恢复

以 WHATWG EventSource 为准，先核对代理链和 HTTP 版本，fetch 流式解析器须另测。

[server-sent-events.html](https://html.spec.whatwg.org/multipage/server-sent-events.html) · [Using_server-sent_events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
SSE-07 | 重连等待字段失效 | retry 原始字段与重连时间 | 分别提供纯数字和带单位值后断流 | 解析有效毫秒值，无同步重试风暴 | 浏览器可额外退避
SSE-08 | 命名事件丢失 | event 字段与注册监听器类型 | 交替发送默认和命名事件 | 每类事件只到对应处理器 | onmessage 不接收所有类型
SSE-09 | 数据跨块截断 | 字节边界和解析器缓冲 | 拆分 UTF-8 字符及 CRLF 再送空行 | 正文无乱码且只派发一次 | 网络块不对应事件
SSE-10 | 多标签页连接排队 | 协商协议、连接数与 pending 时长 | 逐个开页并发普通 GET 再关闭流 | 连接释放后请求可推进 | HTTP/2 按流预算另算
SSE-11 | 组件离开后复连 | close、readyState 和服务器在线数 | 断流等待重连时卸载页面组件 | 关闭后不再建立连接 | 暂时网络失败本应自动重连
SSE-12 | 历史游标超窗 | Last-Event-ID、最早可重播序号 | 断开至日志截断后重连 | 触发业务重同步或明确缺口 | 浏览器不负责保存服务端历史
