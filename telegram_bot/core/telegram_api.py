# telegram_bot/core/telegram_api.py
from __future__ import annotations

import asyncio
from typing import IO, Any, Dict, Optional

import requests
from telethon import TelegramClient
from telethon.sessions import StringSession

# --------------------------------------------------------------------
# Constants / errors
# --------------------------------------------------------------------

API_BASE = "https://api.telegram.org"
HTTP_TIMEOUT = 30  # seconds


class TelegramAPIError(Exception):
    """Friendly error for Telegram send/delete failures."""


# --------------------------------------------------------------------
# Shared helpers
# --------------------------------------------------------------------

def _endpoint(bot_token: str, method: str) -> str:
    return f"{API_BASE}/bot{bot_token}/{method}"


def _ensure_chat_id(chat_id: Optional[str]) -> str:
    chat_id = (chat_id or "").strip()
    if not chat_id:
        raise TelegramAPIError("Please provide a chat ID.")
    return chat_id


def _reset_file_pointer(f: IO[bytes]) -> None:
    try:
        f.seek(0)
    except Exception:
        pass


# --------------------------------------------------------------------
# Bot API (HTTP) – send
# --------------------------------------------------------------------

def _send_via_botapi(
    *,
    bot_token: str,
    chat_id: str,
    text: str = "",
    image_file: Optional[IO[bytes]] = None,
    parse_mode: str = "HTML",
) -> Dict[str, Any]:
    """
    Send a text or photo via Telegram Bot API.
    Returns: {"ok": True, "message_id": int|None, "raw": dict}
    """
    if not bot_token:
        raise TelegramAPIError("Missing bot token.")
    chat_id = _ensure_chat_id(chat_id)

    if image_file:
        _reset_file_pointer(image_file)
        url = _endpoint(bot_token, "sendPhoto")
        filename = getattr(image_file, "name", "upload.jpg")
        content_type = getattr(getattr(image_file, "content_type", None) or image_file, "content_type", "image/jpeg")
        files = {"photo": (filename, image_file.read(), content_type)}
        data = {"chat_id": chat_id, "caption": text or "", "parse_mode": parse_mode}
        resp = requests.post(url, data=data, files=files, timeout=HTTP_TIMEOUT)
    else:
        url = _endpoint(bot_token, "sendMessage")
        data = {"chat_id": chat_id, "text": text or "", "parse_mode": parse_mode}
        resp = requests.post(url, data=data, timeout=HTTP_TIMEOUT)

    try:
        payload = resp.json()
    except Exception:
        raise TelegramAPIError(f"Telegram error (non-JSON): HTTP {resp.status_code}")

    if not payload.get("ok"):
        raise TelegramAPIError(payload.get("description") or "Unknown Telegram API error")

    result = payload.get("result") or {}
    return {"ok": True, "message_id": result.get("message_id"), "raw": result}


# --------------------------------------------------------------------
# Telethon (MTProto) – send
# --------------------------------------------------------------------

async def _atelethon_send(
    client: TelegramClient,
    chat_id: str,
    text: str,
    image_file: Optional[IO[bytes]],
):
    # Telethon parse mode key is "html"
    if image_file:
        _reset_file_pointer(image_file)
        msg = await client.send_file(chat_id, image_file, caption=text or "", parse_mode="html")
    else:
        msg = await client.send_message(chat_id, text or "", parse_mode="html")
    return msg


async def _atelethon_send_async(
    api_id: int,
    api_hash: str,
    string_session: str,
    chat_id: str,
    text: str,
    image_file: Optional[IO[bytes]],
):
    async with TelegramClient(StringSession(string_session), int(api_id), api_hash) as client:
        return await _atelethon_send(client, chat_id, text, image_file)


def _send_via_telethon(
    *,
    api_id: int,
    api_hash: str,
    string_session: str,
    chat_id: str,
    text: str = "",
    image_file: Optional[IO[bytes]] = None,
) -> Dict[str, Any]:
    """
    Send a text or photo via Telethon.
    Returns: {"ok": True, "message_id": int|None, "raw": dict|None}
    """
    if not (api_id and api_hash and string_session):
        raise TelegramAPIError("Missing Telethon credentials.")
    chat_id = _ensure_chat_id(chat_id)

    try:
        # Works in normal Django request threads
        msg = asyncio.run(
            _atelethon_send_async(api_id, api_hash, string_session, chat_id, text, image_file)
        )
    except RuntimeError:
        # Fallback if an event loop is already running (e.g., some ASGI setups)
        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            msg = loop.run_until_complete(
                _atelethon_send_async(api_id, api_hash, string_session, chat_id, text, image_file)
            )
        finally:
            try:
                loop.close()
            finally:
                asyncio.set_event_loop(None)

    return {
        "ok": True,
        "message_id": getattr(msg, "id", None),
        "raw": msg.to_dict() if hasattr(msg, "to_dict") else None,
    }


# --------------------------------------------------------------------
# Auto – send (prefer Telethon)
# --------------------------------------------------------------------

def send_message_auto(
    *,
    bot: Any,
    chat_id: str,
    text: str = "",
    image_file: Optional[IO[bytes]] = None,
) -> Dict[str, Any]:
    """
    Prefer Telethon if the bot has api_id/api_hash/string_session; otherwise
    use Bot API if a bot_token exists; otherwise raise.

    Returns: {"ok": True, "message_id": <int or None>, "raw": ...}
    """
    if getattr(bot, "api_id", None) and getattr(bot, "api_hash", None) and getattr(bot, "string_session", None):
        return _send_via_telethon(
            api_id=int(bot.api_id),
            api_hash=bot.api_hash,
            string_session=bot.string_session,
            chat_id=chat_id,
            text=text,
            image_file=image_file,
        )

    if getattr(bot, "bot_token", None):
        return _send_via_botapi(
            bot_token=bot.bot_token,
            chat_id=chat_id,
            text=text,
            image_file=image_file,
        )

    raise TelegramAPIError("No Telegram credentials configured (Telethon or Bot API).")


# --------------------------------------------------------------------
# Bot API (HTTP) – delete
# --------------------------------------------------------------------

def _delete_via_botapi(
    *,
    bot_token: str,
    chat_id: str,
    message_id: int,
) -> Dict[str, Any]:
    """
    Delete a message via Telegram Bot API.
    Returns: {"ok": True}
    """
    if not bot_token:
        raise TelegramAPIError("Missing bot token.")
    chat_id = _ensure_chat_id(chat_id)
    if not message_id:
        raise TelegramAPIError("message_id is required.")

    url = _endpoint(bot_token, "deleteMessage")
    data = {"chat_id": chat_id, "message_id": int(message_id)}
    resp = requests.post(url, data=data, timeout=HTTP_TIMEOUT)

    try:
        payload = resp.json()
    except Exception:
        raise TelegramAPIError(f"Telegram delete error (non-JSON): HTTP {resp.status_code}")

    if not payload.get("ok"):
        # e.g.: {"ok":false,"error_code":400,"description":"Bad Request: message to delete not found"}
        raise TelegramAPIError(payload.get("description") or "Unknown Telegram API error")

    return {"ok": True}


# --------------------------------------------------------------------
# Telethon (MTProto) – delete
# --------------------------------------------------------------------

async def _atelethon_delete(client: TelegramClient, chat_id: str, message_id: int) -> bool:
    await client.delete_messages(chat_id, [int(message_id)])
    return True


async def _atelethon_delete_async(
    api_id: int,
    api_hash: str,
    string_session: str,
    chat_id: str,
    message_id: int,
) -> bool:
    async with TelegramClient(StringSession(string_session), int(api_id), api_hash) as client:
        return await _atelethon_delete(client, chat_id, message_id)


def _delete_via_telethon(
    *,
    api_id: int,
    api_hash: str,
    string_session: str,
    chat_id: str,
    message_id: int,
) -> Dict[str, Any]:
    """
    Delete a message via Telethon.
    Returns: {"ok": True}
    """
    if not (api_id and api_hash and string_session):
        raise TelegramAPIError("Missing Telethon credentials.")
    chat_id = _ensure_chat_id(chat_id)
    if not message_id:
        raise TelegramAPIError("message_id is required.")

    try:
        result = asyncio.run(
            _atelethon_delete_async(api_id, api_hash, string_session, chat_id, message_id)
        )
    except RuntimeError:
        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(
                _atelethon_delete_async(api_id, api_hash, string_session, chat_id, message_id)
            )
        finally:
            try:
                loop.close()
            finally:
                asyncio.set_event_loop(None)

    return {"ok": bool(result)}


# --------------------------------------------------------------------
# Auto – delete (prefer Telethon)
# --------------------------------------------------------------------

def delete_message_auto(
    *,
    bot: Any,
    chat_id: str,
    message_id: int,
) -> Dict[str, Any]:
    """
    Delete a message using Telethon (if available) or Bot API fallback.

    Returns {"ok": True} or raises TelegramAPIError on failure.
    """
    if getattr(bot, "api_id", None) and getattr(bot, "api_hash", None) and getattr(bot, "string_session", None):
        return _delete_via_telethon(
            api_id=int(bot.api_id),
            api_hash=bot.api_hash,
            string_session=bot.string_session,
            chat_id=chat_id,
            message_id=message_id,
        )

    if getattr(bot, "bot_token", None):
        return _delete_via_botapi(
            bot_token=bot.bot_token,
            chat_id=chat_id,
            message_id=message_id,
        )

    raise TelegramAPIError("No Telegram credentials configured (Telethon or Bot API).")
