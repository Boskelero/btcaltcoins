# telegram_bot/core/telegram_api.py
import asyncio
import requests
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import RPCError


API_BASE = "https://api.telegram.org"


class TelegramAPIError(Exception):
    """Friendly error for Telegram send failures."""


# ---------- Bot API (fallback) ----------
def _endpoint(bot_token: str, method: str) -> str:
    return f"{API_BASE}/bot{bot_token}/{method}"


def _send_via_botapi(*, bot_token: str, chat_id: str, text: str = "",
                     image_file=None, parse_mode: str = "HTML"):
    if not bot_token:
        raise TelegramAPIError("Missing bot token.")
    chat_id = (chat_id or "").strip()
    if not chat_id:
        raise TelegramAPIError("Please provide a chat ID.")

    timeout = 30

    if image_file:
        # ensure pointer at start
        try:
            image_file.seek(0)
        except Exception:
            pass

        url = _endpoint(bot_token, "sendPhoto")
        files = {
            "photo": (
                getattr(image_file, "name", "upload.jpg"),
                image_file.read(),
                getattr(getattr(image_file, "content_type", None) or image_file, "content_type", "image/jpeg"),
            )
        }
        data = {"chat_id": chat_id, "caption": text or "", "parse_mode": parse_mode}
        resp = requests.post(url, data=data, files=files, timeout=timeout)
    else:
        url = _endpoint(bot_token, "sendMessage")
        data = {"chat_id": chat_id, "text": text or "", "parse_mode": parse_mode}
        resp = requests.post(url, data=data, timeout=timeout)

    try:
        j = resp.json()
    except Exception:
        raise TelegramAPIError(f"Telegram error (non-JSON): HTTP {resp.status_code}")

    if not j.get("ok"):
        raise TelegramAPIError(j.get("description") or "Unknown Telegram API error")

    result = j.get("result") or {}
    return {"ok": True, "message_id": result.get("message_id"), "raw": result}


# ---------- Telethon (preferred) ----------
async def _atelethon_send(client: TelegramClient, chat_id: str, text: str, image_file):
    # Telethon parse mode key is "html"
    if image_file:
        try:
            image_file.seek(0)
        except Exception:
            pass
        msg = await client.send_file(chat_id, image_file, caption=text or "", parse_mode="html")
    else:
        msg = await client.send_message(chat_id, text or "", parse_mode="html")
    return msg


async def _atelethon_send_async(api_id: int, api_hash: str, string_session: str,
                                chat_id: str, text: str, image_file):
    async with TelegramClient(StringSession(string_session), int(api_id), api_hash) as client:
        return await _atelethon_send(client, chat_id, text, image_file)


def _send_via_telethon(*, api_id: int, api_hash: str, string_session: str,
                       chat_id: str, text: str = "", image_file=None):
    if not (api_id and api_hash and string_session):
        raise TelegramAPIError("Missing Telethon credentials.")
    chat_id = (chat_id or "").strip()
    if not chat_id:
        raise TelegramAPIError("Please provide a chat ID.")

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


# ---------- Auto (prefers Telethon) ----------
def send_message_auto(*, bot, chat_id: str, text: str = "", image_file=None):
    """
    Prefer Telethon if bot has api_id/api_hash/string_session; otherwise
    use Bot API if bot_token exists; otherwise raise.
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



# telegram_bot/core/telegram_api.py
import asyncio
import requests

class TelegramAPIError(Exception):
    pass

API_BASE = "https://api.telegram.org"
def _endpoint(bot_token: str, method: str) -> str:
    return f"{API_BASE}/bot{bot_token}/{method}"

# ---------- Bot API delete ----------
def _delete_via_botapi(*, bot_token: str, chat_id: str, message_id: int) -> dict:
    if not bot_token:
        raise TelegramAPIError("Missing bot token.")
    if not (chat_id and message_id):
        raise TelegramAPIError("chat_id and message_id are required.")

    url = _endpoint(bot_token, "deleteMessage")
    data = {"chat_id": chat_id, "message_id": int(message_id)}

    resp = requests.post(url, data=data, timeout=30)

    try:
        j = resp.json()
    except Exception:
        raise TelegramAPIError(f"Telegram delete error (non-JSON): HTTP {resp.status_code}")

    if not j.get("ok"):
        # Typical: {"ok":false,"error_code":400,"description":"Bad Request: message to delete not found"}
        raise TelegramAPIError(j.get("description") or "Unknown Telegram API error")

    return {"ok": True}

# ---------- Telethon delete ----------
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import RPCError

async def _atelethon_delete(client: TelegramClient, chat_id: str, message_id: int):
    # OK if it raises no exception
    await client.delete_messages(chat_id, [int(message_id)])
    return True

async def _atelethon_delete_async(api_id: int, api_hash: str, string_session: str,
                                  chat_id: str, message_id: int):
    async with TelegramClient(StringSession(string_session), int(api_id), api_hash) as client:
        return await _atelethon_delete(client, chat_id, message_id)

def _delete_via_telethon(*, api_id: int, api_hash: str, string_session: str,
                         chat_id: str, message_id: int) -> dict:
    if not (api_id and api_hash and string_session):
        raise TelegramAPIError("Missing Telethon credentials.")
    if not (chat_id and message_id):
        raise TelegramAPIError("chat_id and message_id are required.")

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
            except Exception:
                pass
            asyncio.set_event_loop(None)

    return {"ok": bool(result)}

# ---------- Auto (prefer Telethon) ----------
def delete_message_auto(*, bot, chat_id: str, message_id: int) -> dict:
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
