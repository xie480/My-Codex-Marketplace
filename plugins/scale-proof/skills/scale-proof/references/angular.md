# Angular

按 Angular 与 RxJS 版本检查 HttpClient、Signals 和 DestroyRef，旧项目核对对应退订方式。

## 检查与复验

[making-requests](https://angular.dev/guide/http/making-requests) · [take-until-destroyed](https://angular.dev/ecosystem/rxjs-interop/take-until-destroyed) · [signals](https://angular.dev/guide/signals)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
NGC-01 | 冷请求多订阅 | HttpClient Observable 的订阅位置 | 模板和组件同时订阅 | 请求次数符合共享设计 | 引用同一 Observable 不保证单次发送
NGC-02 | 组件离开未退订 | takeUntilDestroyed 与上下文归属 | 路由销毁后源继续发值 | 实例不再接收 | 根服务的销毁周期不同于组件
NGC-03 | 切换请求误撤写 | switchMap 与服务端写入确认 | 连续输入触发两笔保存 | 保留约定的每次写或最终结果 | 取消订阅不能撤销已提交动作
NGC-04 | 类型泛型掩盖坏包 | 响应泛型与解码步骤 | 返回缺字段的成功响应 | 错误被隔离，旧有效状态可追踪 | 泛型不是运行时校验
NGC-05 | 动态依赖切换 | computed 条件分支与实际读取 | 切换依赖再更新旧分支 | 只响应当前有效依赖 | 未执行分支不是已跟踪依赖
NGC-06 | 信号等值抑制 | 自定义 equality 与嵌套可变值 | 只修改关键版本字段 | 下游正确更新 | 对象内部改变不必然通知

## 并发边界与故障恢复

按应用主版本核实独立组件、OnPush、SSR 水合和 @defer 支持。仅在生产构建上量化分包收益。

[hydration](https://angular.dev/guide/hydration) · [defer](https://angular.dev/guide/templates/defer) · [skipping-subtrees](https://angular.dev/best-practices/skipping-subtrees) · [making-requests](https://angular.dev/guide/http/making-requests) · [take-until-destroyed](https://angular.dev/ecosystem/rxjs-interop/take-until-destroyed) · [signals](https://angular.dev/guide/signals)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
NGC-07 | 输入同引用导致跳检 | OnPush 输入身份与变更检测轨迹 | 父组件原地修改后再替换对象 | 应更新子树在约定时刻显示新值 | 子树事件可能额外触发检查
NGC-08 | 手动写入子组件属性 | ViewChild 赋值和 markForCheck | 通过组件引用更新后不触发其他事件 | 无额外点击也能显示新状态 | 模板绑定路径另计
NGC-09 | 延迟块仍进入首包 | @defer 依赖及块外引用 | 冷启动前后比对构建分块和网络请求 | 可延迟依赖仅按约定加载 | @placeholder 的依赖会提前加载
NGC-10 | 嵌套延迟触发瀑布 | 内外触发器与 chunk 开始时间 | 弱网进入视口后逐层展开 | 量化触发至可用的串行等待 | 预取与真正渲染需分开计时
NGC-11 | 水合前操作丢失 | 事件回放配置、处理器与请求次数 | 延迟脚本时点击服务端按钮 | 承诺接收的操作执行一次 | 未启用回放应核对禁用或原生路径
NGC-12 | 水合长期不稳定 | 应用稳定信号和长驻计时器 | 启动前后分别注册轮询 | 水合清理可在预算内完成 | 显式跳过水合的子树另算
