# Next.js

先看 App 或 Pages Router、框架主版本和 cacheComponents，以下缓存项只用于匹配的 App Router 模式。

## 检查与复验

[caching](https://nextjs.org/docs/app/guides/caching) · [revalidatePath](https://nextjs.org/docs/app/api-reference/functions/revalidatePath) · [self-hosting](https://nextjs.org/docs/app/guides/self-hosting)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
NX-01 | 请求级去重误用 | 渲染请求边界与数据源访问数 | 同一渲染和两次独立导航对照 | 复用范围符合数据生命周期 | 同次渲染去重不代表跨请求缓存
NX-02 | 个性化数据串用 | 缓存函数入参与身份分区 | 两个角色交错访问相同路径 | 各自只见授权数据 | 路径相同不代表响应可共享
NX-03 | 路径失效不全 | revalidatePath 的范围与共享数据引用 | 列表修改后分别访问列表和详情 | 相关页面按时收敛 | 单路径失效不等于所有数据标签失效
NX-04 | 客户端仍见旧值 | Router Cache 与服务端失效发起点 | 后台更新后回退再刷新 | 区分客户端与源站陈旧窗口 | 服务端失效未必立即刷新当前视图
NX-05 | 多副本缓存分裂 | 自托管缓存处理器与实例标识 | 在 A 失效后从 B 读取 | 所有副本按约定收敛 | 单节点复验不能覆盖多实例
NX-06 | 滚动部署版本偏差 | 构建标识与旧客户端资源 | 保留旧标签页再发布测试构建 | 旧动作可安全恢复且不重复提交 | 首访成功不能证明旧会话正常

## 并发边界与故障恢复

Next.js App Router，区分静态与动态路由、生产预取和开发模式。核实版本及 Cache Components 开关。

[linking-and-navigating](https://nextjs.org/docs/app/getting-started/linking-and-navigating) · [fetching-data](https://nextjs.org/docs/app/getting-started/fetching-data) · [server-and-client-components](https://nextjs.org/docs/app/getting-started/server-and-client-components) · [caching](https://nextjs.org/docs/app/guides/caching) · [revalidatePath](https://nextjs.org/docs/app/api-reference/functions/revalidatePath) · [self-hosting](https://nextjs.org/docs/app/guides/self-hosting)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
NX-07 | 独立请求意外串行 | Server Component 中 await 顺序及服务端跨度 | 分别延迟两个独立数据源 | 关键路径符合依赖图 | 后一步依赖前一步结果时不能强并行
NX-08 | 慢布局阻塞反馈 | layout 中未缓存读取和 loading 边界 | 只延迟布局读取再导航 | 分别记录首反馈和最终内容 | 同段 loading 未必覆盖布局等待
NX-09 | 共享加载边界过宽 | Suspense 位置与流式块到达时刻 | 只延迟次要面板 | 关键内容按承诺提前可用 | 响应首字节不等于关键区可交互
NX-10 | 链接密集预取挤占 | 生产构建 Link 数与预取字节 | 快速滚动长列表后点击冷链接 | 预取收益与交互请求排队同时计量 | 开发模式不能代表生产预取
NX-11 | 共享布局残留租户状态 | 布局复用和客户端状态初始化 | 同布局内切换业务实体再回退 | 应重置的状态随实体隔离 | 保留全局导航状态属于预期
NX-12 | 客户端边界扩大水合 | use client 导入图与脚本执行时长 | 同数据比较局部交互岛和父级边界 | 核对下载量、长任务与首击延迟 | 服务端传入的 children 不必进入客户端包
