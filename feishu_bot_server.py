from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass

from dotenv import load_dotenv

import lark_oapi as lark
from lark_oapi import ws
from lark_oapi.api.im.v1 import CreateMessageRequest, CreateMessageRequestBody, P2ImMessageReceiveV1


@dataclass(frozen=True)
class Settings:
    app_id: str
    app_secret: str
    domain: str
    log_level: lark.LogLevel
    encrypt_key: str
    verification_token: str


def _parse_log_level(value: str) -> lark.LogLevel:
    normalized = (value or "").strip().upper()
    if normalized in {"WARN", "WARNING"}:
        return lark.LogLevel.WARNING
    if normalized in {"ERROR"}:
        return lark.LogLevel.ERROR
    if normalized in {"DEBUG"}:
        return lark.LogLevel.DEBUG
    return lark.LogLevel.INFO


def _load_settings() -> Settings:
    app_id = (os.getenv("FEISHU_APP_ID") or "").strip()
    app_secret = (os.getenv("FEISHU_APP_SECRET") or "").strip()
    if not app_id or not app_secret:
        raise ValueError("FEISHU_APP_ID/FEISHU_APP_SECRET are required.")
    domain = (os.getenv("FEISHU_DOMAIN") or "https://open.feishu.cn").strip()
    log_level = _parse_log_level(os.getenv("FEISHU_LOG_LEVEL") or "INFO")
    encrypt_key = (os.getenv("FEISHU_ENCRYPT_KEY") or "").strip()
    verification_token = (os.getenv("FEISHU_VERIFICATION_TOKEN") or "").strip()
    return Settings(app_id=app_id, app_secret=app_secret, domain=domain, log_level=log_level, encrypt_key=encrypt_key, verification_token=verification_token)


def _build_lark_client(settings: Settings) -> lark.Client:
    return lark.Client.builder().app_id(settings.app_id).app_secret(settings.app_secret).domain(settings.domain).log_level(settings.log_level).build()


def _try_get_text_message_content(event: P2ImMessageReceiveV1) -> str | None:
    if event.event is None or event.event.message is None:
        return None
    if event.event.message.message_type != "text":
        return None
    raw = event.event.message.content or ""
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return None
    text = payload.get("text")
    if not isinstance(text, str):
        return None
    return text.strip()


def _send_text_message(client: lark.Client, chat_id: str, text: str) -> None:
    req = CreateMessageRequest.builder().receive_id_type("chat_id").request_body(CreateMessageRequestBody.builder().receive_id(chat_id).msg_type("text").content(json.dumps({"text": text}, ensure_ascii=False)).build()).build()
    resp = client.im.v1.message.create(req)
    if resp.success():
        return
    lark.logger.error("send message failed, code=%s msg=%s log_id=%s troubleshooter=%s", resp.code, resp.msg, resp.get_log_id(), resp.get_troubleshooter())


def _build_event_handler(settings: Settings, api_client: lark.Client) -> lark.EventDispatcherHandler:
    def on_message_receive(event: P2ImMessageReceiveV1) -> None:
        if event.event is None or event.event.sender is None or event.event.message is None:
            return
        if (event.event.sender.sender_type or "") != "user":
            return
        chat_id = event.event.message.chat_id or ""
        if not chat_id:
            return
        text = _try_get_text_message_content(event)
        if not text:
            return
        if text.startswith("/echo "):
            _send_text_message(api_client, chat_id, text.removeprefix("/echo ").strip())
            return
        if text == "/help":
            _send_text_message(api_client, chat_id, "命令：/echo <内容>，/help。")
            return
        _send_text_message(api_client, chat_id, f"收到：{text}")
    return lark.EventDispatcherHandler.builder(settings.encrypt_key, settings.verification_token, settings.log_level).register_p2_im_message_receive_v1(on_message_receive).build()


def main(argv: list[str]) -> int:
    load_dotenv()
    try:
        settings = _load_settings()
    except ValueError as exc:
        print(f"配置错误：{exc}", file=sys.stderr)
        print("请参考 .env.example 配置环境变量，然后运行：.venv/bin/python feishu_bot_server.py", file=sys.stderr)
        return 2
    api_client = _build_lark_client(settings)
    event_handler = _build_event_handler(settings, api_client)
    ws_client = ws.Client(app_id=settings.app_id, app_secret=settings.app_secret, log_level=settings.log_level, event_handler=event_handler, domain=settings.domain, auto_reconnect=True)
    lark.logger.info("feishu bot ws client starting, domain=%s log_level=%s", settings.domain, settings.log_level.name)
    ws_client.start()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
