# 浏览器 · 载入链路与传输

使用发布构建、同设备同网络。分别定义冷 HTTP 缓存、暖 HTTP 缓存、Service Worker 和预加载，不从一次零传输推断命中。

## 文档与网络

[optimize-lcp](https://web.dev/articles/optimize-lcp) · [PerformanceResourceTiming](https://developer.mozilla.org/en-US/docs/Web/API/PerformanceResourceTiming)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
LD-01 | 冷态被污染 | 上下文创建点与服务端请求数 | 隔离新上下文首访 | 目标资源确实走网络
LD-02 | 热态仍下载 | 缓存头、URL 指纹与传输大小 | 正常二次导航 | 可缓存资源按策略复用
LD-03 | 协商缓存误认 | ETag、If-None-Match、304 | 资源未变与更新分别重验 | 未变少传正文，更新获取新版本
LD-04 | Service Worker 遮蔽 | 控制者与 workerStart | 受控与无注册环境对照 | 缓存来源明确，版本一致
LD-05 | 跨源计时受限 | Timing-Allow-Origin 与资源归属 | 同源及授权跨源对照 | 不可见字段按缺测，非零成本结论
LD-06 | 资源记录溢出 | 缓冲区满事件与服务端计数 | 加载大量小资源 | 条目完整或声明缺口
LD-07 | DNS 与建连 | domainLookup、connect 与连接复用 | 首次连接和复用对照 | 复用零值不混入新建成本
LD-08 | 首字节慢 | responseStart、服务耗时与往返 | 同页面不同网络和后端延时 | 能区分网络与服务等待
LD-09 | 传输压缩 | encodedBodySize 与 decodedBodySize | 相同文本开启和关闭压缩 | 体积改善且解码成本可接受

## 首屏关键依赖

[vitals](https://web.dev/articles/vitals) · [optimize-lcp](https://web.dev/articles/optimize-lcp) · [PerformanceResourceTiming](https://developer.mozilla.org/en-US/docs/Web/API/PerformanceResourceTiming)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
LD-10 | 主图发现过晚 | 资源开始时点与 DOM 插入标记 | 静态发现和脚本插入对照 | LCP 资源发现延迟达标
LD-11 | 首屏误懒加载 | loading 属性与实际视口 | 移动与桌面分别首访 | 主视觉请求及时发起
LD-12 | 预加载浪费 | preload 的 as、凭据及实际 URL | 核对重复下载与未使用项 | 预载被消费且无重复传输
LD-13 | 过多高优先级 | fetchpriority 与瀑布队列 | 移除非关键高优先资源对照 | 关键项不被挤占
LD-14 | 响应式图片失配 | currentSrc、sizes 与 DPR | 不同宽度和像素比 | 下载尺寸与显示需求相符
LD-15 | 字体阻塞 | 字体请求、font-display 和文字可见点 | 延迟字体及失败对照 | 正文可读且布局稳定
LD-16 | 样式链串行 | CSS 导入链和首次绘制 | 限制网络测关键样式到达 | 首屏渲染阻塞在预算内
LD-17 | 脚本解析阻塞 | 同步脚本位置、defer 与执行时间 | 延迟非关键脚本 | 核心内容可独立呈现
LD-18 | 分包瀑布 | 依赖发起链和动态导入 | 首次使用嵌套组件 | 无超预算串行空档
LD-19 | 接口依赖瀑布 | 数据请求依赖图 | 逐一延迟独立接口 | 必需串行可解释，其余不互阻
LD-20 | 离线恢复 | 资源版本与失败缓存 | 加载中断后恢复网络 | 无混合版本，重试可完成

## 复验示例

对 LD-02 与 LD-03 用同一构建先访、正常复访、变更 ETag 后重验。将缓存策略、服务端访问次数、响应码、transferSize、decodedBodySize 和 Service Worker 控制状态按资源对齐。未访问服务端、304 和重新下载应独立计数。

[Caching](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Caching) · [PerformanceNavigationTiming](https://developer.mozilla.org/en-US/docs/Web/API/PerformanceNavigationTiming)

## 边界与恢复复验

[resourcetimingbufferfull_event](https://developer.mozilla.org/en-US/docs/Web/API/Performance/resourcetimingbufferfull_event)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
LD-21 | 清缓冲误清其他采集器数据 | 不同监控 SDK 对 clearResourceTimings 的调用顺序 | 一个监听者响应满事件，另一个稍后导出 | 独立采集器不会因全局清空而失去必需证据
LD-22 | 跨窗口污染 | clearResourceTimings 与异步回调顺序 | 首屏末尾请求跨入路由切换 | 按发起点或归属规则分配，迟到条目只计一次
LD-23 | 资源条目重复消费 | buffered observer 与主动查询的交集 | 在资源加载后才接入观察器 | 同一加载不计两次，同 URL 真实重取也不被误删
LD-24 | 采集器堆增长 | 扩容策略与导出频率 | 多轮页面内导航并持续新增资源 | 按批导出且缓存上限可解释，监控本身不保留整页历史
