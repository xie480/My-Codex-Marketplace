# 记录请求示例

以下为合成数据。使用同一独立测试库，每个 JSON 块单独送入标准输入。真实执行前按授权缩减字段内容和命令范围。

```json
{"grants":["init"],"commands":[{"op":"init"}]}
```

```json
{"grants":["topic","checkpoint","archive"],"commands":[
 {"op":"topic","id":"wal","title":"WAL 能否并行写","tags":"数据库","source":"manual","first_seen":"2026-12-31"},
 {"op":"start","id":"s1","topic":"wal","started":"2026-12-31T10:00:00+08:00","question":"两个连接能同时写吗"},
 {"op":"claim","id":"c1","session":"s1","speaker":"user","body":"可以同时写","scope":"同一 SQLite 库","kind":"fact","status":"disputed"},
 {"op":"revise","id":"c2","session":"s1","previous":"c1","body":"允许一读一写","scope":"同库 WAL 模式","kind":"fact","status":"supported","reason":"澄清并发类型"},
 {"op":"review","session":"s1","ended":"2026-12-31T10:08:00+08:00","summary":"区分读写与双写","question":"长读如何影响检查点","review":"已限定并发类型，迁移未评估"}
]}
```

```json
{"grants":["read"],"commands":[{"op":"check"},{"op":"search","field":"id","query":"wal"}]}
```
