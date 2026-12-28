# Svelte 与 SvelteKit

## 检查与复验

Svelte 5 使用 runes 模式，路由项适用于 SvelteKit 2。区分服务器 load、通用 load 和浏览器生命周期，旧版响应式语法另查。

[$effect](https://svelte.dev/docs/svelte/$effect) · [lifecycle-hooks](https://svelte.dev/docs/svelte/lifecycle-hooks) · [state-management](https://svelte.dev/docs/kit/state-management) · [load](https://svelte.dev/docs/kit/load) · [each](https://svelte.dev/docs/svelte/each) · [performance](https://svelte.dev/docs/kit/performance)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
SV-01 | 异步挂载丢清理 | onMount 返回值与订阅句柄 | 挂载后立即离开并等待异步启动完成 | 晚到资源也被释放 | async 回调返回 Promise 不会直接注册析构
SV-02 | 效果重跑叠加资源 | $effect 注册的定时器和清理函数 | 连续修改依赖后卸载 | 每轮前清理旧实例且卸载后归零 | 独立效果可以共存
SV-03 | 异步读取漏追踪 | $effect 内 await 前后的状态访问 | 仅改变异步段读取的参数 | 需要更新的请求能重新触发 | 同步段未读取的值不会自动成为依赖
SV-04 | 效果回写自触发 | 同一效果内状态读取和赋值次数 | 一次输入后停止操作并观察更新次数 | 无持续自激或重复请求 | 收敛到稳定值的有限更新另计
SV-05 | SSR 依赖浏览器效果 | $effect 生成的数据和服务端响应 | 对比首个 HTML 与水合后状态 | 要求服务端可见的内容在初始输出存在 | 浏览器专属测量本就应延后
SV-06 | 无键列表绑定错行 | each 键与行内编辑状态 | 编辑中途删除首行并重排 | 草稿和焦点属于原记录 | 完全无状态行可按位置复用
SV-07 | 模块全局存储泄漏 | 服务端 store、locals 与请求边界 | 两个身份交错执行服务端 load | 返回值和派生状态按请求隔离 | 进程级只读字典可共享
SV-08 | 路由复用保留旧派生值 | 页面初始化变量和 $derived 数据依赖 | 在同一动态路由切换参数 | 标题和详情同步反映新数据 | 页面复用不会保证重新挂载
SV-09 | 父子加载意外串行 | await parent 与独立 fetch 起点 | 仅延迟父加载，查看子请求何时开始 | 独立请求可重叠并减少关键等待 | 依赖父结果的请求必须等待
SV-10 | 失效依赖未登记 | depends、fetch 资源标识和 invalidate 参数 | 写后仅失效目标资源 | 受影响的 load 重跑且无关布局稳定 | 自定义数据库访问未必可自动追踪
SV-11 | 水合重复网络请求 | 通用 load 使用的 fetch 来源与序列化响应 | SSR 后记录水合期间同 URL 调用 | 区分服务端调用和真实浏览器回源 | 读取内联结果不等于再次联网
SV-12 | 流式分支失败失控 | 返回的未决 Promise 和 await 错误分支 | 先发页面外壳再拒绝次要数据 | 主页面可用且失败分支有恢复入口 | 响应发出后不能依赖更改 HTTP 状态
