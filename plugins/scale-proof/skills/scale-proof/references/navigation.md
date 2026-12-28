# 浏览器 · 页面与路由跳转

先拆跨文档导航、同文档路由、历史恢复。起点为真实输入时间，分别记录 URL、目标内容、可操作状态和绘制机会。以下上限取本项目相同设备的预算。

## 文档边界

[Working_with_the_History_API](https://developer.mozilla.org/en-US/docs/Web/API/History_API/Working_with_the_History_API) · [PerformanceNavigationTiming](https://developer.mozilla.org/en-US/docs/Web/API/PerformanceNavigationTiming) · [measure](https://developer.mozilla.org/en-US/docs/Web/API/Performance/measure)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
NAV-01 | 首访深链 | 服务端重写与目标内容标志 | 全新上下文直接进入详情 | 正确内容可见且可操作
NAV-02 | 重定向链 | 服务端跳转日志与导航计时 | 未登录与已登录分别进入 | 无循环，累计耗时达标
NAV-03 | 完整重载误用 | document 请求与导航条目 | 点击站内链接检查文档身份 | 符合设计的跳转类型
NAV-04 | 前进后退错位 | pushState、replaceState 与 popstate | A→B→C 后连续回退前进 | URL、内容与历史长度一致
NAV-05 | 同路由参数变化 | 页面实例复用和加载键 | 详情 1 跳详情 2 | 新参数触发正确数据更新
NAV-06 | 查询与锚点 | 筛选状态、hash 和滚动定位 | 带参数刷新再回退 | 筛选与锚点恢复正确
NAV-07 | 滚动恢复抢跑 | scrollRestoration 与列表高度 | 长列表底部进详情后返回 | 数据就绪后位置仍正确

## 单页切换

[Working_with_the_History_API](https://developer.mozilla.org/en-US/docs/Web/API/History_API/Working_with_the_History_API) · [measure](https://developer.mozilla.org/en-US/docs/Web/API/Performance/measure) · [optimize-inp](https://web.dev/articles/optimize-inp)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
NAV-08 | 守卫串行等待 | 鉴权、权限与数据请求标记 | 分别延迟独立守卫 | 关键路径可解释且在预算内
NAV-09 | 分包等待 | 动态导入时间与挂载标记 | 冷路由与二次跳转对照 | 分包耗时有归属，目标可交互
NAV-10 | 预取误计 | 指针悬停与资源开始时间 | 键盘直达对照悬停进入 | 预取成本单列，未预取也可用
NAV-11 | 加载态抢报 | 骨架、正文和可用按钮标志 | 故意延迟核心数据 | 计时截止不早于可用内容
NAV-12 | 过渡白屏 | 切换截图序列与帧标记 | 限速时交替两视图 | 空白持续时间符合预算
NAV-13 | 多次快速导航 | 导航 ID、取消与提交记录 | A→B→C 让 B 最后返回 | 最终只展示 C
NAV-14 | 跳转被拒 | 离开确认和 pending 状态 | 拒绝跳转后再正常导航 | 原状态可用，无残留遮罩
NAV-15 | 懒加载失败 | chunk 加载错误与恢复动作 | 使测试静态资源短时缺失 | 失败可见，恢复后能进入且不刷新循环
NAV-16 | 焦点丢失 | activeElement 与键盘顺序 | 纯键盘进入再回退 | 目标可操作，焦点不留在隐藏树

## 恢复路径

[bfcache](https://web.dev/articles/bfcache) · [PerformanceNavigationTiming](https://developer.mozilla.org/en-US/docs/Web/API/PerformanceNavigationTiming)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
NAV-17 | 误认 bfcache | pageshow.persisted 与文档身份 | 真实跨文档回退 | 区分恢复与普通 history 加载
NAV-18 | 冻结期间数据变化 | pageshow 与数据版本 | 离开后修改底层测试数据再返回 | 按时效约定重验状态
NAV-19 | 重复恢复绑定 | pagehide、pageshow 与订阅计数 | 反复跨页返回后点击 | 单次执行且连接不叠加
NAV-20 | 失去恢复资格 | DevTools 的未命中原因 | 对照移除可疑生命周期处理 | 证据支持原因，回退加载仍达标

## 复验示例

对 NAV-11 同时打三个标记，分别是目标 URL 更新、目标商品内容出现、购买按钮可用。延迟价格接口并真实点击入口。若记录在骨架出现时已结束，而按钮仍禁用，则先修正计量方法再谈性能回归。用直接深链和列表内跳转分别复验。

## 边界与恢复复验

[pageshow_event](https://developer.mozilla.org/en-US/docs/Web/API/Window/pageshow_event) · [bfcache](https://web.dev/articles/bfcache)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
NAV-21 | 冻结中挂起的会话期限 | 到期绝对时刻与恢复后的首次操作 | 在第二个文档停留超过租期再返回 | 恢复时重新校验期限，暂停的倒计时不能延长权限
NAV-22 | 返回后重复派发一次性动作 | 初始化埋点、表单提交与 pageshow 分支 | 第二文档返回第一文档，观察请求序号与内存计数 | 恢复原状态时没有重复提交或重复水合
NAV-23 | 重载与恢复混算 | navigation.type、pageshow 和恢复时间标记 | 重载、后退、前进各取样 | 分组计算，不以 document 原始 load 时长代表恢复
NAV-24 | 生命周期指标复用 | 恢复轮次 ID 与 observer 缓冲 | 同一文档恢复两次 | 历史记录不重复计入当前交互或当前恢复样本
