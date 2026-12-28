# React · 并发渲染与生命周期

仅在实际 React 子树加载。记录 React 版本、根模式、开发 StrictMode 与生产构建，开发期重复调用用于查清理缺陷，发布时延另测。

## 副作用与状态

[useEffect](https://react.dev/reference/react/useEffect) · [useSyncExternalStore](https://react.dev/reference/react/useSyncExternalStore)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RC-01 | 渲染写外部状态 | 组件体中的订阅或写请求 | 中断渲染后重试 | 未提交渲染无外部写入
RC-02 | Effect 残留 | setup 与 cleanup 配对 | 严格模式重挂再卸载 | 有效订阅仅一份，卸载清零
RC-03 | 闭包陈旧 | 依赖数组与读取的 props | 修改参数后触发旧计时器 | 读取契约要求的版本
RC-04 | 依赖引用抖动 | 对象依赖创建点 | 无关父更新重复触发 | 连接和请求无意外重建
RC-05 | 异步响应覆盖 | 清理标志或取消信号 | 先后两次依赖变化逆序完成 | 旧响应不提交
RC-06 | 批量更新丢计数 | 闭包值与函数式更新 | 同事件连续递增 | 计数符合操作次数
RC-07 | 列表键错配 | key 来源与子树本地状态 | 编辑行后插入或重排 | 编辑状态跟随正确实体
RC-08 | 外部快照不稳定 | getSnapshot 返回引用 | 存储未变时反复读取 | 不产生更新循环
RC-09 | 并发快照撕裂 | subscribe 与快照版本 | 渲染期间外部更新 | 同次提交的多个读者版本一致

## 过渡与挂起

[useTransition](https://react.dev/reference/react/useTransition) · [Suspense](https://react.dev/reference/react/Suspense)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RC-10 | 输入更新降级 | 受控输入和 transition 边界 | 连续打字同时更新慢列表 | 输入即时，结果允许滞后
RC-11 | 异步过渡逆序 | await 后更新与版本处理 | 后发操作先完成 | 最终状态符合最新意图
RC-12 | 过渡阻塞反馈 | isPending 与禁用范围 | 非关键区域持续挂起 | 必要操作仍可达
RC-13 | 边界过大 | Suspense 层次与 fallback | 只延迟次要组件 | 已就绪主体不被整体移除
RC-14 | 挂起重复加载 | 渲染时新建 Promise 的位置 | 反复重试未完成依赖 | 请求次数有界且可完成
RC-15 | 懒模块拒绝 | 错误边界与恢复条件 | 动态导入失败后重试 | 可恢复且无重复提交

## 提交性能

[Profiler](https://react.dev/reference/react/Profiler) · [useEffect](https://react.dev/reference/react/useEffect)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RC-16 | 父层级联 | Profiler 提交次数与实际耗时 | 仅改变单行 | 无关子树开销在预算内
RC-17 | 上下文扩散 | Provider value 与消费者范围 | 只更新低相关字段 | 消费者更新范围可解释
RC-18 | 缓存比较失误 | memo 比较器和函数属性 | 更新回调但保持显示文本 | 交互使用正确闭包
RC-19 | 提交后连锁更新 | Effect 设置可派生状态 | 输入一次记录提交次数 | 没有持续重复提交
RC-20 | 测量污染 | 开发工具、构建类型和 Profiler 开销 | 相同场景复跑发布构建 | 对外报告区分诊断耗时与用户等待

## 复验示例

验证 RC-02 时开发构建检查订阅建立、清理、重新建立是否对称，再用发布构建重复导航。按当前挂载实例统计处理器，卸载后再发送一次合成事件。开发期多执行一次 setup 并不足以证明泄漏，重点是存活处理器和额外副作用。

[StrictMode](https://react.dev/reference/react/StrictMode) · [queueing-a-series-of-state-updates](https://react.dev/learn/queueing-a-series-of-state-updates)

## 边界与恢复复验

[hydrateRoot](https://react.dev/reference/react-dom/client/hydrateRoot) · [renderToString](https://react.dev/reference/react-dom/server/renderToString)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
RC-21 | 伪水合 | 服务端原始节点引用与客户端挂载方式 | hydrateRoot 后比较同一按钮对象并触发首次点击 | 复用原节点且一次输入只产生一次状态转换
RC-22 | 服务端客户端首帧漂移 | onRecoverableError、时间和区域设置 | 分别固定和改变首屏日期或 locale | 一致样本无恢复错误，差异组保留诊断证据
RC-23 | 过早 root.render | 水合完成标记与更新触发点 | 依赖尚未就绪时推送状态 | 未意外清空服务端内容或丢失首个动作
RC-24 | 多根标识碰撞 | 服务端和客户端 identifierPrefix 与 useId | 并排渲染两个同构表单并交叉水合 | label 和输入控件一一对应，前后缀匹配
RC-25 | 流式语义混用 | renderToString、Suspense 与真实响应块 | 依赖挂起时对比字符串输出和流式入口 | 区分 fallback 首显、真实内容抵达和可操作三个时点
