# Nuxt

## 检查与复验

Nuxt 4.x，按实际渲染模式、Nitro 适配器和路由规则检查。Nuxt 3 需逐项确认响应式深度、去重和取消支持。

[use-async-data](https://nuxt.com/docs/4.x/api/composables/use-async-data) · [state-management](https://nuxt.com/docs/4.x/getting-started/state-management) · [rendering](https://nuxt.com/docs/4.x/guide/concepts/rendering) · [use-fetch](https://nuxt.com/docs/4.x/api/composables/use-fetch)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
NU-01 | 服务端状态跨请求共享 | 模块顶层 ref 与 useState 初始化位置 | 两个合成身份交错 SSR | 各自 HTML 和 payload 仅含本请求标记 | 同一客户端导航允许保留共享状态
NU-02 | 异步数据键缺维度 | useAsyncData 键、语言和实体参数 | 快速切换两条同模板路由 | 晚到响应不能覆盖当前实体 | 共享同一资源可复用键
NU-03 | 同键配置冲突 | handler、deep、transform 与 pick | 两个组件同键请求不同字段 | 共享数据结构稳定且符合两端契约 | 不同展示格式可在消费端派生
NU-04 | 水合重复取数 | 服务端 handler 返回值和客户端网络记录 | 对照返回空值与明确空集合的首次加载 | 统计 SSR 到水合的真实源站次数 | 主动刷新另计
NU-05 | 数据处理器重复副作用 | handler 内写操作与刷新调用点 | 执行首次加载、手动刷新及导航返回 | 读路径无重复下单等副作用 | 数据去重不能替代业务幂等
NU-06 | 取消没有传到底层 | dedupe cancel、AbortSignal 与请求完成时间 | 延迟首请求并触发刷新 | 旧结果不覆盖新值，检查底层是否停止 | 客户端取消不撤销服务端写入
NU-07 | 延后去重吞最新意图 | dedupe defer 和 pending 时参数 | 旧请求未完时改变筛选并再次执行 | 最终数据对应最后一次有效选择 | 相同请求合并符合预期
NU-08 | 响应式选项重复触发 | useFetch 的 query、watch 与手动 refresh | 同一交互同时修改多个筛选值 | 对账每次确认的请求次数 | 逐键搜索允许中间请求
NU-09 | 客户端专取首屏空窗 | server false、状态和水合结束时间 | 弱网首次加载再直接访问深链 | 数据未到时不误判空结果且操作受控 | 服务端 HTML 无数据可能是设计选择
NU-10 | 非惰性请求拖住导航 | lazy 配置与 Suspense 等待 | 只延迟非关键面板并连续导航 | 区分路由反馈与面板完成时刻 | 关键鉴权可能必须等待
NU-11 | 嵌套结果更新无反馈 | deep 选项和对象替换路径 | 分别变更深层字段及整体替换 | 目标组件按约定更新 | 浅引用适用于不可变结果
NU-12 | 混合渲染误缓存个性页 | routeRules、swr 或 isr 与缓存维度 | 两个合成用户穿过同一缓存路径 | 命中和再验证阶段均无跨用户内容 | 预渲染公共页可共享
