# TypeScript · 异步边界与类型契约

核对构建实际使用的 tsconfig、声明版本和类型检查步骤。每项同时安排一个编译期反例和一个运行时反例；类型诊断本身不能证明并发缺陷。

## 类型收窄与外部值

[narrowing](https://www.typescriptlang.org/docs/handbook/2/narrowing.html) · [tsconfig](https://www.typescriptlang.org/tsconfig/)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
TS-01 | 请求响应强转 | JSON 直接 as 成功类型 | 传缺失字段的成功包 | 校验失败，不写成功状态
TS-02 | 跨 await 的收窄 | 回调修改已收窄属性 | 挂起时清除目标对象 | 恢复后重新核实身份或使用不可变快照
TS-03 | 错误非 Error | useUnknownInCatchVariables 与断言 | 拒绝字符串或 null | 错误转换不再抛二次异常
TS-04 | 可选字段语义 | exactOptionalPropertyTypes 和补丁合并 | 分别传缺省、undefined 与空值 | 保留和清空行为符合契约
TS-05 | 索引缺失 | noUncheckedIndexedAccess 与任务表 | 任务完成前删除条目 | 晚到回调安全退出
TS-06 | 非空断言 | 异步资源上的惊叹号 | 就绪前调用或销毁后回调 | 无空引用，生命周期可辨
TS-07 | 状态布尔组合 | loading、error、data 分散赋值 | 并行成功与失败交错 | 只进入允许的联合状态
TS-08 | 分支遗漏 | switch 穷尽性与 never | 加入 cancelled 变体 | 编译或测试能发现未处理分支
TS-09 | 宽泛判别器 | 自定义类型谓词只判一字段 | 同形异义的版本化消息 | 版本与必需字段同时验证

## 函数与泛型

[functions](https://www.typescriptlang.org/docs/handbook/2/functions.html) · [utility-types](https://www.typescriptlang.org/docs/handbook/utility-types.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
TS-10 | void 回调漏等 | 接收 () => void 的异步实参 | 传入延迟拒绝函数 | 契约明示谁负责等待及接错
TS-11 | 异步清理签名 | 释放函数类型与调用处 | 延迟释放并立即重新打开 | 后继资源不会被旧清理误删
TS-12 | 泛型结果伪保证 | request<T> 不接受解码器 | 错误 T 与真实载荷配对 | 调用边界不能直接采信任意 T
TS-13 | Awaited 推导偏差 | 包装器与 PromiseLike 声明 | 传嵌套 thenable | 类型与实际展开结果一致
TS-14 | 元组关联丢失 | Promise.all 入参宽化 | 调换两种异步返回值 | 编译检查或解码阻止错配
TS-15 | 可选回调参数 | 把必要的取消信号标为可选 | 缺省调用与显式取消 | 必须取消的路径不丢信号
TS-16 | 重载实现偏差 | 同步与异步重载及实现分支 | 不同参数组合逐一运行 | 返回形态与声明一致

## 结构兼容与运行环境

[tsconfig](https://www.typescriptlang.org/tsconfig/) · [type-compatibility](https://www.typescriptlang.org/docs/handbook/type-compatibility.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
TS-17 | 回调参数过窄 | strictFunctionTypes 与方法签名 | 宽事件源派发非预期子类 | 监听器不访问缺失属性
TS-18 | 只读浅层共享 | Readonly 包含可变嵌套对象 | 等待期间从另一引用修改 | 快照不随外部写入漂移
TS-19 | 跨域 ID 混用 | 同为 string 的作业与租户键 | 交换两种标识调用取消 | 类型或运行时拒绝错取消
TS-20 | 宿主声明混用 | lib、types 和实际部署目标 | 分别在无 DOM 与无 Node 环境加载 | 无只在声明中存在的 API

## 复验示例

验证 TS-02 时保留一份对象引用，在 if 收窄后等待可控 Promise；等待期间让另一个任务移除对象属性。分别记录项目编译器检查结果与实际调用行为。若业务需要最新值，恢复后检查实体版本；若要求启动时快照，核对捕获值是否仍引用可变子对象。

## 边界与恢复复验

[reference](https://www.typescriptlang.org/docs/handbook/modules/reference.html)

编号 | 适用场景与易错点 | 代码或配置证据 | 隔离复验 | 通过条件
---|---|---|---|---
TS-21 | 类型入口与运行入口不一致 | moduleResolution、exports 与实际加载路径 | 分别从 import 和 require 入口运行异步 client | 两种形态的关闭与取消方法真实存在
TS-22 | 跨包双实例 | 同一包的 ESM 与 CJS 导出及模块缓存 | 两种入口各取得一次连接池 | 单例范围清楚，总连接预算不意外翻倍
TS-23 | 类型导入擦除 | import type 与副作用注册代码 | 执行真实编译产物并触发消息处理 | 必须的注册在运行时已发生
TS-24 | 别名解析漂移 | paths 与运行器的模块解析表 | 从发布包启动后台 Worker | 依赖可解析，初始化失败不会无限拉起
