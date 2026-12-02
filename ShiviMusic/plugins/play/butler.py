# ===========================================================
# 🎩 AI MUSIC BUTLER
#
# User bole  : "Love songs play karo"
# Bot kare   : mood detect -> us mood ki playlist apne aap banaye -> VC me bajaye
#
#   Love songs play karo        (group me normal text, command nahi chahiye)
#   sad gaane chalao
#   play party songs
#   bhajan laga do
#   /butler love songs          (command se bhi chalta hai)
#   /butler                     (usage + mood list)
#
# Moods : sad 😢 | romantic 🌹 | love ❤️ | party 🎉 | bhakti 🙏
#
# Kaise kaam karta hai:
#   * Mood detect + songs laana -> plugins/play/mood.py (same engine)
#   * VC me bajana / queue / permission check -> plugins/play/favourites.py
#   * Plain text tabhi pakadta hai jab 3 cheezein ho:
#       play word (play/chalao/bajao/laga do...) + music word (song/gaane/
#       bhajan...) + koi mood.  Isse normal chat ya "/play <song>" disturb
#       nahi hota.
# ===========================================================

import asyncio
import html
import re
import time
import traceback

from pyrogram import filters
from pyrogram.enums import ChatType, ParseMode

from ShiviMusic import app
from ShiviMusic.plugins.misc.kirti_ai import _has_name
from ShiviMusic.plugins.play.favourites import _can_play, _start_stream
from ShiviMusic.plugins.play.mood import MOODS, detect_mood, fetch_mood_tracks
from config import BANNED_USERS

PLAYLIST_SIZE = 10  # butler ek baar me kitne songs ki playlist banayega
COOLDOWN_SEC = 20  # ek user ke liye spam guard
MAX_WORDS = 12  # lamba message = normal chat, ignore

# Play ka matlab nikalne wale shabd
_PLAY_WORDS = (
    "play", "plz play", "chalao", "chala do", "chalado", "chala de", "bajao", "baja do",
    "bajado", "baja de", "laga do", "lagao", "lagado", "laga de", "sunao", "suna do",
    "sunado", "suna de", "start",
    "चलाओ", "चला दो", "बजाओ", "बजा दो", "लगाओ", "लगा दो", "सुनाओ", "सुना दो", "प्ले",
)
# "gaane / songs" jaisa music word
_MUSIC_WORDS = (
    "song", "songs", "gana", "gaana", "gane", "gaane", "geet", "music", "playlist",
    "bhajan", "bhajans", "aarti", "track", "tracks",
    "गाना", "गाने", "गीत", "संगीत", "म्यूजिक", "सॉन्ग", "सॉन्ग्स", "भजन", "आरती",
)

_LOCKS: dict = {}
_LAST: dict = {}


def _has_word(text: str, w: str) -> bool:
    if w.isascii():
        return re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", text) is not None
    return w in text


def _any(text: str, words) -> bool:
    return any(_has_word(text, w) for w in words)


def butler_mood(text: str):
    """Text me 'play + music word + mood' ho to mood key, warna None."""
    text = (text or "").lower().strip()
    if not text or len(text.split()) > MAX_WORDS:
        return None
    if not (_any(text, _PLAY_WORDS) and _any(text, _MUSIC_WORDS)):
        return None
    return detect_mood(text)


def _usage_text() -> str:
    moods = " • ".join(f"{d['emoji']} {d['label']}" for d in MOODS.values())
    return (
        "<b>🎩 ᴀɪ ᴍᴜsɪᴄ ʙᴜᴛʟᴇʀ</b>\n"
        "<blockquote><b>ʙᴏʟᴏ ᴋɪ ᴋᴀɪsᴇ ɢᴀᴀɴᴇ ᴄʜᴀʜɪʏᴇ, ᴘʟᴀʏʟɪsᴛ ᴍᴇʀᴀ ᴋᴀᴀᴍ.</b></blockquote>\n"
        "<b>ᴇxᴀᴍᴘʟᴇ :</b>\n"
        "<code>Love songs play karo</code>\n"
        "<code>/butler sad songs</code>\n\n"
        f"<b>ᴍᴏᴏᴅs :</b> {moods}"
    )


def _playlist_text(key: str, tracks: list) -> str:
    d = MOODS[key]
    rows = "\n".join(
        f"{i}. {html.escape(t['title'][:45])}" for i, t in enumerate(tracks, 1)
    )
    return (
        f"<b>🎩 ʙᴜᴛʟᴇʀ ɴᴇ {d['emoji']} {d['label']} ᴘʟᴀʏʟɪsᴛ ʙᴀɴᴀ ᴅɪ</b>\n"
        f"<blockquote expandable>{rows}</blockquote>\n"
        "<i>ᴘʟᴀʏ sʜᴜʀᴜ ʜᴏ ʀᴀʜᴀ ʜᴀɪ...</i>"
    )


async def _butler_play(message, key: str):
    chat_id = message.chat.id
    user = message.from_user

    if message.chat.type == ChatType.PRIVATE:
        return await message.reply_text(
            "🎧 Playlist VC me bajti hai, ye group me use karo."
        )
    err = await _can_play(chat_id, user.id)
    if err:
        return await message.reply_text(err)

    lock = _LOCKS.setdefault(chat_id, asyncio.Lock())
    if lock.locked():
        return await message.reply_text("⏳ Butler pehle se playlist bana raha hai, ruko.")
    async with lock:
        d = MOODS[key]
        mystic = await message.reply_text(
            f"<b>🎩 {d['emoji']} {d['label']} ᴘʟᴀʏʟɪsᴛ ʙᴀɴᴀ ʀᴀʜᴀ ʜᴜɴ...</b>",
            parse_mode=ParseMode.HTML,
        )
        tracks = await fetch_mood_tracks(chat_id, key, count=PLAYLIST_SIZE)
        if not tracks:
            return await mystic.edit_text(
                "<b>❌ ᴀʙʜɪ sᴏɴɢs ɴᴀʜɪ ᴍɪʟᴇ, ᴅᴏʙᴀʀᴀ ᴛʀʏ ᴋᴀʀᴏ.</b>",
                parse_mode=ParseMode.HTML,
            )
        await mystic.edit_text(
            _playlist_text(key, tracks), parse_mode=ParseMode.HTML
        )
        songs = [
            {"vidid": t["vidid"], "title": t["title"], "dur": t["duration_min"]}
            for t in tracks
        ]
        await _start_stream(chat_id, user, songs, f"Butler ({d['label']})")


# ---------------------------------------------------------------
# /butler command
# ---------------------------------------------------------------
@app.on_message(
    filters.command(["butler", "aibutler", "musicbutler"]) & ~BANNED_USERS
)
async def butler_command(client, message):
    try:
        arg = " ".join(message.command[1:]).strip()
        key = detect_mood(arg) if arg else None
        if not key:
            return await message.reply_text(_usage_text(), parse_mode=ParseMode.HTML)
        await _butler_play(message, key)
    except Exception:
        traceback.print_exc()


# ---------------------------------------------------------------
# Plain text: "Love songs play karo"
# group=8 -> kirti_ai (group=7) ke baad. Agar message me bot ka naam hai
# to kirti_ai hi handle karta hai, yahan skip.
# ---------------------------------------------------------------
@app.on_message(
    filters.text
    & filters.group
    & ~filters.via_bot
    & ~filters.regex(r"^[/!.]")
    & ~BANNED_USERS,
    group=8,
)
async def butler_text(client, message):
    try:
        if not message.from_user:
            return
        text = (message.text or "").strip()
        key = butler_mood(text)
        if not key:
            return
        if _has_name(text.lower()):
            return

        now = time.time()
        if now - _LAST.get(message.from_user.id, 0) < COOLDOWN_SEC:
            return
        _LAST[message.from_user.id] = now

        await _butler_play(message, key)
    except Exception:
        traceback.print_exc()
