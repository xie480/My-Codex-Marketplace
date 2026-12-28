# 浏览器 · 异步竞争与资源释放

用独立上下文、可控制响应顺序的本地服务和真实交互。按页面挂载、隐藏、恢复、卸载采集请求数与资源持有者。

## 请求生命周期

[AbortController](https://developer.mozilla.org/en-US/docs/Web/API/AbortController) · [Using_Fetch](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
BR-01 | 搜索结果倒灌 | 请求序号、状态写入处 | 先输入 A 后 B，反序响应 | 始终展示 B 的结果
BR-02 | 误取消新请求 | 共享 AbortController 的赋值 | 旧请求 finally 晚于新请求启动 | 新信号仍有效
BR-03 | 解析阶段过期 | response.json 后的写入 | 响应头到达后切换视图 | 旧正文不会改写新页面
BR-04 | 取消误报失败 | catch 区分主动取消与超时 | 路由离开及真实超时对照 | 取消不弹业务错误，超时可见
BR-05 | HTTP 错误当成功 | response.ok 和解码顺序 | 返回含合法 JSON 的错误状态 | 不写成功缓存
BR-06 | 重复提交 | 点击、回车和重试入口 | 双击并在响应前切页返回 | 一笔意图一种终态
BR-07 | 跨租户请求合并 | 缓存键与身份版本 | 切换账号后请求同资源 | 旧身份结果不复用
BR-08 | 刷新风暴 | 并发未授权响应与刷新队列 | 多请求同时失效，刷新也失败 | 单轮协调且等待者全部退出
BR-09 | 流式取消 | reader 与流取消路径 | 仅消费首段便切换 | 后续传输停止或证实必要

## 页面持有资源

[addEventListener](https://developer.mozilla.org/en-US/docs/Web/API/EventTarget/addEventListener) · [memory-problems](https://developer.chrome.com/docs/devtools/memory-problems)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
BR-10 | 匿名监听器残留 | 回调身份和 capture 参数 | 反复挂载后派发一次事件 | 只触发当前实例
BR-11 | 事件委托重复 | 根节点与子组件的处理边界 | 嵌套按钮触发冒泡 | 一次意图仅执行一次
BR-12 | 观察器未断开 | ResizeObserver 等引用链 | 移除大量观察节点再 GC | 无持续保留的脱离节点
BR-13 | 轮询重入 | 定时间隔与请求时长 | 响应慢于周期后隐藏页面 | 并发受限，恢复不补发洪峰
BR-14 | 动画循环泄漏 | 帧句柄和递归注册位置 | 多次显示隐藏动画 | 隐藏后无无效帧任务
BR-15 | 对象 URL 遗留 | createObjectURL 与 revoke 路径 | 多轮预览替换、取消 | 失效资源释放且当前预览可用
BR-16 | 持久连接重复 | 断线重连计时器与订阅表 | 离开时恰逢重连 | 无幽灵订阅，恢复后一次投递
BR-17 | 脱离 DOM 泄漏 | 堆快照 retaining path | 同一路径往返多批后比较 | 旧页面集合可回收

## 后台计算

[memory-problems](https://developer.chrome.com/docs/devtools/memory-problems) · [Using_web_workers](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Using_web_workers)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
BR-18 | Worker 未终止 | 构造、终止和共享所有权 | 中途关闭所属页面组件 | 私有工作者释放，共享者不误杀
BR-19 | 过时计算结果 | 消息中的任务编号 | 让旧计算最后返回 | 只采纳活跃版本
BR-20 | 跨线程堆放大 | 结构化克隆与可转移对象 | 重复传大数组并测峰值 | 内存在预算内，发送端不再误读已转移对象

## 复验示例

核对 BR-01 至 BR-03 时让 A 先返回头部并延迟正文，B 先完成，再放行 A。记录请求代次、abort 时点、解析完成与实际渲染实体。重复一次让 A 在请求头前取消，区分传输终止和应用层抑制过期提交。

[revokeObjectURL_static](https://developer.mozilla.org/en-US/docs/Web/API/URL/revokeObjectURL_static) · [disconnect](https://developer.mozilla.org/en-US/docs/Web/API/ResizeObserver/disconnect)

## 边界与恢复复验

[Page_Visibility_API](https://developer.mozilla.org/en-US/docs/Web/API/Page_Visibility_API)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
BR-21 | 隐藏状态误判 | visibilityState 与 blur 处理器 | 窗口失焦但页面可见，再切后台 | 按实际可见性调整任务，不把失焦当作卸载
BR-22 | 后台倒计时漂移 | 定时器减一与绝对到期时刻 | 隐藏超过剩余时间后返回 | 按当前时间重算，无补跑洪峰
BR-23 | 恢复瞬间请求风暴 | visibilitychange、focus 与路由刷新入口 | 多次切出切入后恢复网络 | 同一资源只有约定的在途刷新
BR-24 | 离开时统计丢失 | hidden 与页面终止事件的采集点 | 在交互后切后台再恢复 | 按页面生命周期去重，重复可见不重复上报同一终态
