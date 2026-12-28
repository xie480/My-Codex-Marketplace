# 移动 Web 生命周期

先区分真实移动浏览器、WebView 与模拟视口，冻结和丢弃按实际平台能力测试。

## 检查与复验

[page-lifecycle-api](https://developer.chrome.com/docs/web-platform/page-lifecycle-api) · [Visual_Viewport_API](https://developer.mozilla.org/en-US/docs/Web/API/Visual_Viewport_API) · [onLine](https://developer.mozilla.org/en-US/docs/Web/API/Navigator/onLine)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
MW-01 | 进程被回收 | hidden 前持久化点与恢复标记 | 合成页面切后台后重建文档 | 已确认草稿可恢复 | 移动端不保证触发 unload
MW-02 | 冻结占用资源 | freeze 时数据库连接与锁 | 冻结当前页再从另一标签操作 | 不阻塞其他页的关键操作 | 隐藏未必进入冻结
MW-03 | 被丢弃后重复提交 | wasDiscarded 支持与幂等键 | 请求途中恢复新文档 | 先核对上次提交状态 | 恢复内存状态不能代替业务凭证
MW-04 | 软键盘遮挡 | visualViewport 高度与焦点框 | 真机唤起键盘后切换输入框 | 提交入口可见可触达 | 缩窄桌面窗口无法复现系统键盘
MW-05 | 缩放引起重复布局 | visualViewport 的 scroll 与 resize | 连续缩放并滚动固定工具栏 | 无持续布局反馈且不遮挡 | 布局视口未变不代表可视区域不变
MW-06 | 网络恢复误判 | onLine 与实际请求结果 | 网络接口可用但隔离服务不可达 | 依据真实响应决定重放 | online 事件不保证服务可达

## 并发边界与故障恢复

按真实操作系统和浏览器内核版本分组。模拟器只能复验事件处理逻辑，耗电、进程回收和网络切换须另留设备证据。

[Page_Visibility_API](https://developer.mozilla.org/en-US/docs/Web/API/Page_Visibility_API) · [Screen_Wake_Lock_API](https://developer.mozilla.org/en-US/docs/Web/API/Screen_Wake_Lock_API) · [Pointer_events](https://developer.mozilla.org/en-US/docs/Web/API/Pointer_events) · [page-lifecycle-api](https://developer.chrome.com/docs/web-platform/page-lifecycle-api) · [Visual_Viewport_API](https://developer.mozilla.org/en-US/docs/Web/API/Visual_Viewport_API) · [onLine](https://developer.mozilla.org/en-US/docs/Web/API/Navigator/onLine)

编号 | 触发条件与错误模式 | 代码或运行证据 | 隔离复验 | 判据 | 反例与排除项
---|---|---|---|---|---
MW-07 | 后台定时器节流 | visibilityState 与实际触发间隔 | 隐藏超过轮询周期再恢复 | 按真实经过时间重算过期与剩余量 | 回调次数不能当经过秒数
MW-08 | 多次可见恢复重复启动 | visibilitychange 与轮询任务标识 | 反复前后台切换再稳定停留 | 同一业务只有约定数量的活动循环 | 不同组件可以独立订阅
MW-09 | 唤醒锁意外释放 | WakeLockSentinel.release 和可见性 | 持锁后隐藏再返回 | 仍有需求时按策略重新申请并处理拒绝 | 平台可主动释放锁
MW-10 | 手势取消后状态卡住 | pointercancel 与活动指针表 | 拖动途中触发原生滚动 | 取消后无误提交且下一次可操作 | 不能只在 pointerup 清理
MW-11 | 多指状态互相覆盖 | pointerId 到拖动对象的映射 | 两指交叉移动并先释放一指 | 剩余指针仍控制原目标 | 仅支持单指时可显式忽略次指
MW-12 | 捕获丢失后监听残留 | lostpointercapture 与临时监听器数量 | 拖动时替换节点并重复进入 | 取消路径释放资源且无重复响应 | 正常放开也会失去捕获
