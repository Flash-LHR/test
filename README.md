# 飞书机器人（长连接）服务端示例（Python）

这个示例使用官方 `lark-oapi` Python SDK，通过 **WebSocket 长连接** 接收事件，并在收到文本消息后自动回复。

## 1. 安装依赖

建议使用当前目录的虚拟环境：

```bash
.venv/bin/python -m pip install -r requirements.txt
```

## 2. 配置环境变量

复制示例配置：

```bash
cp .env.example .env
```

然后编辑 `.env`，填入：

- `FEISHU_APP_ID`：应用的 App ID（形如 `cli_xxx`）。
- `FEISHU_APP_SECRET`：应用的 App Secret。
- `FEISHU_DOMAIN`：国内用 `https://open.feishu.cn`，海外用 `https://open.larksuite.com`。
- `FEISHU_LOG_LEVEL`：`DEBUG` / `INFO` / `WARNING` / `ERROR`。

`FEISHU_ENCRYPT_KEY`、`FEISHU_VERIFICATION_TOKEN` 主要用于 HTTP 回调场景；长连接模式下可以先留空。

## 3. 飞书开放平台配置要点

在飞书开放平台里为应用开启机器人能力，并在事件订阅里打开你需要的事件（例如 `消息接收 im.message.receive_v1`）。

## 4. 运行

```bash
.venv/bin/python feishu_bot_server.py
```

在私聊/群聊里对机器人发送：

- `/help`
- `/echo hello`

即可看到机器人回复。
