# Vue

Vue 3，onWatcherCleanup 需 3.5+，旧版本核对回调提供的 onCleanup。

## 检查与复验

[watchers.html](https://vuejs.org/guide/essentials/watchers.html) · [keep-alive.html](https://vuejs.org/guide/built-ins/keep-alive.html) · [performance.html](https://vuejs.org/guide/best-practices/performance.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
VU-01 | 清理注册过晚 | watch 回调中的首个 await | 切换参数时挂起请求 | 同步注册取消并阻止旧提交 | 3.5 的 onWatcherCleanup 不能在 await 后调用
VU-02 | 依赖追踪缺口 | watchEffect 异步读取点 | 仅改变首次挂起后读取的条件 | 必需依赖能触发重算 | 挂起后的读取不自动纳入追踪
VU-03 | 异步创建监听 | 延迟回调内创建 watch 的停止句柄 | 卸载后再改变源 | 旧组件不再执行 | 异步创建未必绑定所属组件
VU-04 | 缓存视图仍轮询 | KeepAlive 的 deactivated 与 activated | 切换缓存页再返回 | 离开时暂停，返回只恢复一份 | 停用不是卸载
VU-05 | 同步监听风暴 | flush sync 与数组批写 | 同一任务连续写入多项 | 回调成本满足交互预算 | 同步模式不享受普通批处理
VU-06 | 深层监听遍历 | deep 范围和实际对象规模 | 固定可见行扩大嵌套层次 | 更新成本受控 | 深层变化时新旧引用可相同

## 并发边界与故障恢复

Vue 3，SSR 与 KeepAlive 按实际使用加载。3.5 以前单独核对 watcher 清理 API。

[ssr.html](https://vuejs.org/guide/scaling-up/ssr.html) · [list.html](https://vuejs.org/guide/essentials/list.html) · [watchers.html](https://vuejs.org/guide/essentials/watchers.html) · [keep-alive.html](https://vuejs.org/guide/built-ins/keep-alive.html) · [performance.html](https://vuejs.org/guide/best-practices/performance.html)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
VU-07 | SSR 请求状态串用 | 模块级 ref、store 与应用创建点 | 两用户并发服务端渲染不同数据 | HTML 与序列化状态各自隔离 | 浏览器单页共享不代表请求间可共享
VU-08 | 服务端创建永久计时器 | setup 副作用及 mounted 边界 | 连续渲染后观察活动计时器 | 完成请求后回落到稳定数量 | SSR 不执行客户端卸载钩子
VU-09 | 列表键复用错行 | v-for 的 key 与子组件本地状态 | 编辑一行时异步插入并重新排序 | 焦点与编辑值仍属于原实体 | 纯静态列表不一定需要局部状态
VU-10 | 更新前测量旧布局 | watch flush、nextTick 与目标 DOM 尺寸 | 同一轮更新列表并滚动到末项 | 测量发生在目标节点更新之后 | DOM 更新完成不等于屏幕已绘制
VU-11 | 浅响应丢更新 | shallowRef 和嵌套写路径 | 比较原地修改与替换根值 | 应可见的状态变更触发视图更新 | 不可变数据允许整块替换
VU-12 | 不稳定属性扩散渲染 | 子组件更新次数及 props 身份 | 大列表只切换一个选中项 | 记录无关行更新时间和帧耗时 | 组件重算不必然产生 DOM 修改
