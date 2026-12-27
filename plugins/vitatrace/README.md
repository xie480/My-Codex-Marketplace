# VitaTrace · 生息

面向本机 Codex 的个人健康记录与随访助手。上游项目：[xie480/VitaTrace v0.1.0](https://github.com/xie480/VitaTrace/releases/tag/v0.1.0)。

## 初次使用（本地私密环境）

1. 安装插件仅注册 Skill，不会自动读取档案、创建记录、开启问询、启动后台程序或联网传输数据。先使用插件的示例提示词了解流程。
2. 本机需要 Python 3.11+（SQLite 支持 `serialize` / `deserialize`）。在此插件目录为实际使用的 Python 环境安装依赖：

   ```powershell
   python -B -m pip install --no-cache-dir -r ./skills/vitatrace/requirements.txt
   ```

3. 在与 Codex 工程、Git 仓库、公共目录和同步目录隔离的本机私有位置创建档案目录。Windows 用户需要限制目录 ACL，仅授权本人及必要的系统进程；Unix 使用权限 0700。
4. 由用户自己的可信本地启动器，从本地凭据库读取随机生成的 32 字节密钥，并仅向受控 CLI 子进程注入：`VITATRACE_HOME`（私有目录绝对路径）、`VITATRACE_PROFILE`（已绑定匿名档案代号）、`VITATRACE_KEY`（32 字节随机密钥的 64 位十六进制表示）。不要在聊天、终端命令参数、持久环境变量、脚本、日志、Git 仓库或同步盘中暴露密钥；密钥与加密备份分开保管。插件不会生成或替你收集真实密钥，也不会寻找现有档案。
5. 只有明确授权、身份和目录绑定正确、宿主能提供不记日志的私密数据通道时，才调用数据 API（例如，在插件根目录调用 `python -B skills/vitatrace/scripts/vita.py`，受控 stdin 接收 UTF-8 JSON）。没有可信通道或安全配置时仅说明流程或用虚构样例演示，不读写真实数据。
6. 建档必须单独取得同意、核对待存数据、再次确认完成。开启定时问询是另外一项明确授权；仅在宿主具备安全本地执行与私密消息发送能力时登记任务。插件不会自行启用定时任务。停止问询时同步停用宿主任务。

**安全边界：** AES-256-GCM 只保护本机存储，不保证聊天、工具日志或宿主进程隔离；勿向未经授权的云端环境提供健康资料。仅用于记录及沟通，不诊断、开药、调整剂量或替代急救。关键词安全提示不能排除危险，遇明显紧急情况优先联系当地急救。

- [Skill 交互规范](skills/vitatrace/SKILL.md)
- [CLI 与调度协议](skills/vitatrace/references/protocol.md)
- [上游完整使用指南](https://github.com/xie480/VitaTrace/blob/8dc93c102538a6bddeabf9ea8a42b235ead820b8/README.md)
- [许可与来源](NOTICE.md)

## 合成测试

测试不需要真实档案。请在仓库之外指定仅用于测试的空目录为 `VITATRACE_TEST_ROOT`，设置 `TEMP`、`TMP` 指向该目录。清除任何真实的 `VITATRACE_HOME`、`VITATRACE_PROFILE` 和 `VITATRACE_KEY` 环境变量后，执行：

```powershell
python -B -m unittest discover -s tests -v
```

测试自行生成隔离的虚构记录和临时密钥，不得对真实档案执行测试。
