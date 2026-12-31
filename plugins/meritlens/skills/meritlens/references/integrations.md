# 仅作本轮摘要交接

本机协议核对依据为 Finora 的 SKILL.md、references/commands.md 和 GiftMuse 的 SKILL.md、README.md。这里定义会话摘要，不宣称双方支持直连。默认由用户提供脱敏摘要，禁止直接访问私库、账本、关系档案、历史导出或执行对方命令。

分别核对用户对来源、接收方、用途、字段与本次传递的明确授权。摘要仅取 intent、category、budget（amount、currency、hard）、constraints、purpose_scope、confirmed_at、consent。文件中的 consent 不能代替本人授权。缺授权、身份不符、过期、不可用或离线时不使用该数据，说明未结合，并按用户本轮手动条件继续。不得跨目的复用或存入画像。

## Finora

仅当要求考虑目标或消费计划时使用。由 Finora 侧在独立授权下以 report 的 period、purchase 和 notify=false 评估购买影响。notify=true 有提醒记录副作用，plan 会改预算，均不调用。仅接收目标上限、授权可用额度和风险摘要。保留余额目标不能当消费额度。核对日期、周期、币种与金额单位后取适用硬上限的最小值，不擅自换汇或把风险提示变成硬限制。

## GiftMuse

只接收去身份的实体礼物用途、场合期限、总额与单价、必要偏好和禁忌。核对配送和退换，过敏或交叉接触未知不得判安全。关系判断和送礼安排交还 GiftMuse。

GiftMuse 的 plan 可经 --allow-finora 配合 --finora 接收当日聚合文件（schema 为 finora_disposable_v1，含 currency、disposable、as_of，按纪念日时区）。这是其接收格式，未确认 Finora 可导出，不能据此自动读取或转发。不得借用 EverDate 的授权。

回传另行确认接收方和内容，仅给候选、公开证据链接、理由、风险和待核实项。未经授权只在当前会话展示，不外发。
