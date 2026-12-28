# 浏览器 · 渲染与交互性能

区分真实用户分布与实验室观测。页面级 Web Vitals 使用适配当前版本的采集库；受控交互只报告本次事件或应用定义时延。

## 绘制与稳定性

[vitals](https://web.dev/articles/vitals) · [optimize-lcp](https://web.dev/articles/optimize-lcp) · [optimize-cls](https://web.dev/articles/optimize-cls)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RN-01 | 首个内容过晚 | FCP 与样式、脚本完成时间 | 移除非关键阻塞做对照 | 首个有效内容达到预算
RN-02 | 最大内容候选变化 | LCP 条目与元素类型 | 异步替换标题和大图 | 按最终可观测候选归因
RN-03 | 资源已到却未绘制 | 响应结束到 LCP 的间隔 | 延迟脚本、样式分别对照 | 渲染等待可解释且有界
RN-04 | 图片尺寸跳动 | 元素占位与偏移来源 | 慢图片进入视口 | 预留比例正确，周边内容稳定
RN-05 | 字体切换偏移 | 字形度量与换行位置 | 后加载字体对比本地替代 | 无超预算的换行位移
RN-06 | 动态插入偏移 | 异步横幅前后几何位置 | 正文可见后插入通知 | 不意外推移阅读区
RN-07 | 交互后延迟偏移 | hadRecentInput 与事件时间线 | 点击后延迟返回扩展内容 | 正确区分输入排除项与晚到偏移
RN-08 | CLS 汇总错误 | 布局偏移会话窗口 | 多次间隔大于一秒的偏移 | 按最大窗口统计，非全程简单累加

## 事件响应

[optimize-inp](https://web.dev/articles/optimize-inp) · [PerformanceEventTiming](https://developer.mozilla.org/en-US/docs/Web/API/PerformanceEventTiming)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RN-09 | 输入排队 | processingStart 与 startTime | 主线程繁忙时真实点击 | 排队延迟在目标内
RN-10 | 处理阶段过长 | processingEnd 与处理器栈 | 大列表执行筛选 | 同步处理不阻塞目标帧
RN-11 | 呈现延迟 | 事件结束到后续绘制与帧轨迹 | 最小逻辑触发大 DOM 更新 | 绘制开销能与业务计算分离
RN-12 | 重复计算交互 | interactionId 与输入序列 | 一次点击产生多个事件 | 同一交互按规范关联
RN-13 | 短事件缺样 | Event Timing 支持与 durationThreshold | 快慢点击对照 | 无条目不等同零延迟
RN-14 | 键盘输入滞后 | 连续按键、组合输入与更新队列 | 快速中英文输入 | 回显跟随输入，最终文本正确

## 帧与布局

[optimize-cls](https://web.dev/articles/optimize-cls) · [optimize-inp](https://web.dev/articles/optimize-inp)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RN-15 | 强制同步布局 | 写样式后读几何值的调用栈 | 批量变更尺寸对照分批读写 | 无超预算反复 layout
RN-16 | 长列表节点膨胀 | DOM 数量、样式计算和可见范围 | 连续滚动并回到顶部 | 节点有界且定位准确
RN-17 | 滚动卡顿 | 帧间隔与主线程任务轨迹 | 同设备重复长滚动 | 慢帧比例达标，记录刷新率
RN-18 | 动画昂贵重绘 | 绘制区域、合成层与 GPU 压力 | 对照关闭特定动画 | 定位到具体图层且反馈可用
RN-19 | 窗口变化重排 | resize 处理器与布局次数 | 切横屏和连续缩放 | 无反馈环路，布局稳定
RN-20 | 水合前点击丢失 | 首屏可见点、处理器注册点 | 脚本到达前后各点一次 | 可用状态真实，动作不丢不重

## 复验示例

复验 RN-09 至 RN-11 时选择固定列表长度下的同一点击，在 trace 上关联事件开始、处理开始、处理结束以及下一次呈现。分别减少无关长任务、处理器计算和渲染节点做单变量对照。若 Event Timing 未暴露条目，保留应用代理值和缺测原因，禁止命名为 INP。

[avoid-large-complex-layouts-and-layout-thrashing](https://web.dev/articles/avoid-large-complex-layouts-and-layout-thrashing) · [rendering-performance](https://web.dev/articles/rendering-performance)

## 边界与恢复复验

[optimize-long-tasks](https://web.dev/articles/optimize-long-tasks)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RN-21 | 分片无让出 | 连续 Promise 微任务与主线程轨迹 | 长数组计算每段 await 已完成任务 | 以输入任务实际插入为证，不能仅按代码分段判断
RN-22 | 总阻塞时间误用 | 任务起止与测量窗口 | 混合多个短任务和一个长任务 | 只累计有效窗口中超过门槛的阻塞部分，不等同现场 INP
RN-23 | 让出后状态变旧 | 任务切片前后数据版本 | 让出时更换筛选条件 | 旧分片不能继续写入新结果
RN-24 | 交互优先级倒置 | 非关键统计与确认反馈先后 | 放大保存后的统计计算 | 用户先看到确认反馈，后台计算仍能完成
