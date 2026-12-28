# JavaScript · 异步执行与共享状态

只审查语言语义。用可手动完成的 Promise 控制完成顺序，记录每一步状态和副作用次数。宿主的网络与线程行为另查。

## Promise 链

[Promise](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise) · [async_function](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Statements/async_function)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
JS-01 | 遗漏 return | then 中启动任务后直接返回 | 延迟内层完成 | 外层不会提前报告完成
JS-02 | 异步 executor | new Promise 内使用 async | 首次 await 后抛错 | 调用者收到失败，无悬挂
JS-03 | 异常转成功 | catch 返回普通值 | 触发解析错误 | 失败与合法空结果可区分
JS-04 | 清理覆盖原错 | finally 内抛错或 return | 业务与清理同时失败 | 主因可追踪，资源已处置
JS-05 | 拒绝观察过晚 | 先创建两任务再依次 await | 第二个先失败 | 没有未处理拒绝窗口
JS-06 | 错误逃出 try | try 中直接返回会拒绝的 Promise | 返回后异步拒绝 | 预期本层转换的错误确实转换
JS-07 | 回调重复结算 | 回调包装中 resolve 后继续副作用 | 触发超时和成功两条回调 | 结算及附带动作均只一次
JS-08 | 空输入挂起 | Promise.race 接收动态数组 | 过滤后集合为空 | 调用在约定时间返回或拒绝

## 批量组合

[Promise](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise) · [for-await...of](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Statements/for-await...of)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
JS-09 | forEach 异步漏等 | async 回调的返回值去向 | 最后一项慢且失败 | 汇总等到约定终态
JS-10 | 全量并发爆发 | map 创建任务的时点 | 扩大输入并挂起执行 | 实际同时执行数符合上限
JS-11 | 误以为失败取消同伴 | Promise.all 失败分支 | 首项失败后放行其他写入 | 晚到副作用可控
JS-12 | 部分失败遗漏 | allSettled 的 status 判别 | 混合成功和失败 | 每个输入有对应结果
JS-13 | 误用完成顺序 | 异步 push 与源索引 | 逆序完成批次 | 输出关联正确
JS-14 | 超时后任务继续 | race 输家与取消逻辑 | 超时后旧任务完成 | 旧结果不能覆盖重试
JS-15 | 迭代提前退出 | 异步迭代器 return 与清理 | break 或消费者抛错 | 生产者释放资源

## 执行顺序

[async_function](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Statements/async_function) · [Execution_model](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Execution_model)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
JS-16 | 跨 await 丢更新 | 先读共享值再 await 后赋值 | 两次读取后按相反顺序提交 | 无覆盖丢失
JS-17 | 旧请求清掉新任务 | finally 删除同键在途表 | 替换任务后旧任务结束 | 新实例仍可被复用
JS-18 | 重入破坏状态 | 状态写入间调用外部回调 | 回调同步再次触发入口 | 不暴露非法中间态
JS-19 | 微任务饥饿 | 递归 then 或 queueMicrotask | 长链期间插入宿主任务 | 其他工作获得执行机会
JS-20 | 重复初始化 | 模块级异步懒加载标志 | 初始化未完成时连续调用 | 按约定共享，失败可重新建立

## 复验示例

验证 JS-16 时让两个调用各自读取同一计数，再由测试侧分别兑现两个 Promise。将完成顺序对调重跑，保存读值、计算值和最终提交值。单线程也能观察到覆盖，只有业务要求累加且结果少计时才确认缺陷。

## 边界与恢复复验

[allSettled](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise/allSettled)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
JS-21 | 误把 allSettled 当任务执行器 | 传入函数还是已调用的 Promise | 传入未调用的异步工厂并核对业务计数 | fulfilled 项不能替代真实执行证据，计划数等于启动数
JS-22 | 同步工厂抛错 | 创建 Promise 数组前的同步调用 | 第二个工厂直接 throw，首项稍后拒绝 | 已启动项有人接错，未启动项标明原因
JS-23 | 空批次顺序 | 空 iterable 与 then 回调时点 | 在批次前后排入微任务 | 不假定 then 同步执行，状态转换次序可验证
JS-24 | 永久 pending | 聚合等待没有截止期限 | 一路永不结算其余完成 | 按业务期限报告未完成项并单独回收底层任务
