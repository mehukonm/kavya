# ===========================================================
# 🎩 AI MUSIC BUTLER
#
#   Love songs play karo        (group me normal text, command nahi chahiye)
#   sad gaane chalao
#   play party songs
#   bhajan laga do
#   /kirti love songs   (ya bina "/" ke: kirti love songs)
#   /kirti              (usage + mood list)
#
# Moods : sad 😢 | romantic 🌹 | love ❤️ | party 🎉 | bhakti 🙏 | bhojpuri 🎤
#         sadabahar 📻 | haryanvi 🔥 | harendra nagar 🎙
#         hip hop 🧢 | lofi 🎧
#
# NEW:
#   * Country filter  -> 10 other countries ke songs skip (BLOCKED_COUNTRIES)
#   * Close button    -> playlist message pe ❌ Close
#   * Unlimited songs -> playlist ki limit hata di, rounds me songs laata rehta hai
# ===========================================================

import asyncio
import html
import random
import re
import time
import traceback

from pyrogram import filters
from pyrogram.enums import ChatType, ParseMode
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from ShiviMusic import app
from ShiviMusic.plugins.misc.kirti_ai import _has_name
from ShiviMusic.plugins.play.favourites import _can_play, _start_stream
from ShiviMusic.plugins.play.mood import MOODS, _duration_ok, detect_mood
from ShiviMusic.utils.recommend import _search_many, _unique_songs
from config import BANNED_USERS

SHOW_ROWS = 15  # message me sirf itne songs dikhao (baaki "+N more")
COOLDOWN_SEC = 20  # ek user ke liye spam guard
MAX_WORDS = 12  # lamba message = normal chat, ignore

# ---------------------------------------------------------------
# 🌍 10 other countries jinke songs NAHI chalne chahiye.
# Title/channel me keyword ya unki script mile to song skip.
# Country badalni ho to is dict me edit karo.
# ---------------------------------------------------------------
BLOCKED_COUNTRIES = {
    "Pakistan": ("pakistan", "pakistani", "urdu", "coke studio pakistan", "ary digital"),
    "Bangladesh": ("bangladesh", "bangladeshi"),
    "Korea": ("korean", "kpop", "k-pop", "bts", "blackpink"),
    "Japan": ("japanese", "jpop", "j-pop", "anime"),
    "China": ("chinese", "cpop", "c-pop", "mandarin"),
    "Indonesia": ("indonesia", "indonesian", "lagu"),
    "Turkey": ("turkish", "turkce", "türkçe"),
    "Arab": ("arabic", "arab", "khaleeji"),
    "Russia": ("russian", "russkiy"),
    "Thailand": ("thai", "thailand"),
}
# Non-Indian scripts (Devanagari/Hindi allowed rahegi)
_BLOCKED_SCRIPTS = re.compile(
    "[가-힯"  # Korean
    "぀-ヿ"  # Japanese kana
    "一-鿿"  # Chinese
    "؀-ۿ"  # Arabic / Urdu
    "Ѐ-ӿ"  # Russian
    "฀-๿]"  # Thai
)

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
    "bhajan", "bhajans", "aarti", "track", "tracks", "ragni", "ragini", "rasiya", "lofi", "lo-fi", "lo fi", "rap",
    "गाना", "गाने", "गीत", "संगीत", "म्यूजिक", "सॉन्ग", "सॉन्ग्स", "भजन", "आरती", "रागनी", "रसिया",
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


# ---------------------------------------------------------------
# 🌍 Country filter
# ---------------------------------------------------------------
def is_blocked_track(track: dict) -> bool:
    """True agar song un 10 countries me se kisi ka lagta hai."""
    raw = f"{track.get('title', '')} {track.get('channel', '')}"
    if _BLOCKED_SCRIPTS.search(raw):
        return True
    text = raw.lower()
    return any(_any(text, kws) for kws in BLOCKED_COUNTRIES.values())


async def _collect_tracks(chat_id: int, key: str) -> list:
    """Fast + unlimited: mood ki SAARI queries ek hi baar me search, phir filter."""
    data = MOODS[key]
    pool = await _search_many(list(data["queries"]), None)
    pool = [t for t in pool if _duration_ok(t, data["max_min"])]
    pool = _unique_songs(pool)
    pool = [t for t in pool if not is_blocked_track(t)]
    random.shuffle(pool)
    return pool


# ---------------------------------------------------------------
# UI
# ---------------------------------------------------------------
def _close_markup(user_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton("❌ ᴄʟᴏsᴇ", callback_data=f"butler_close|{user_id}")]]
    )


def _usage_text() -> str:
    moods = " • ".join(f"{d['emoji']} {d['label']}" for d in MOODS.values())
    return (
        "<b>🎩 ᴀɪ ᴍᴜsɪᴄ ʙᴜᴛʟᴇʀ</b>\n"
        "<blockquote><b>ʙᴏʟᴏ ᴋɪ ᴋᴀɪsᴇ ɢᴀᴀɴᴇ ᴄʜᴀʜɪʏᴇ, ᴘʟᴀʏʟɪsᴛ ᴍᴇʀᴀ ᴋᴀᴀᴍ.</b></blockquote>\n"
        "<b>ᴇxᴀᴍᴘʟᴇ :</b>\n"
        "<code>Love songs play karo</code>\n"
        "<code>purane gaane chalao</code>\n"
        "<code>haryanvi songs bajao</code>\n"
        "<code>harendra nagar songs play karo</code>\n"
        "<code>hip hop songs bajao</code>\n"
        "<code>lofi chalao</code>\n"
        "<code>/kirti sad songs</code>\n<code>kirti sad songs</code>\n\n"
        f"<b>ᴍᴏᴏᴅs :</b> {moods}"
    )


def _playlist_text(key: str, tracks: list) -> str:
    d = MOODS[key]
    rows = "\n".join(
        f"{i}. {html.escape(t['title'][:45])}"
        for i, t in enumerate(tracks[:SHOW_ROWS], 1)
    )
    extra = len(tracks) - SHOW_ROWS
    if extra > 0:
        rows += f"\n… +{extra} ᴀᴜʀ ɢᴀᴀɴᴇ"
    return (
        f"<b>🎩 ʙᴜᴛʟᴇʀ ɴᴇ {d['emoji']} {d['label']} ᴘʟᴀʏʟɪsᴛ ʙᴀɴᴀ ᴅɪ</b>\n"
        f"<blockquote expandable>{rows}</blockquote>\n"
        f"<i>ᴛᴏᴛᴀʟ {len(tracks)} ɢᴀᴀɴᴇ • ᴘʟᴀʏ sʜᴜʀᴜ ʜᴏ ʀᴀʜᴀ ʜᴀɪ...</i>"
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
            reply_markup=_close_markup(user.id),
        )
        tracks = await _collect_tracks(chat_id, key)
        if not tracks:
            return await mystic.edit_text(
                "<b>❌ ᴀʙʜɪ sᴏɴɢs ɴᴀʜɪ ᴍɪʟᴇ, ᴅᴏʙᴀʀᴀ ᴛʀʏ ᴋᴀʀᴏ.</b>",
                parse_mode=ParseMode.HTML,
                reply_markup=_close_markup(user.id),
            )
        asyncio.create_task(
            mystic.edit_text(
                _playlist_text(key, tracks),
                parse_mode=ParseMode.HTML,
                reply_markup=_close_markup(user.id),
            )
        )
        songs = [
            {"vidid": t["vidid"], "title": t["title"], "dur": t["duration_min"]}
            for t in tracks
        ]
        await _start_stream(chat_id, user, songs, f"Butler ({d['label']})")


# ---------------------------------------------------------------
# ❌ Close button
# ---------------------------------------------------------------
@app.on_callback_query(filters.regex(r"^butler_close\|") & ~BANNED_USERS)
async def butler_close(client, query):
    try:
        owner_id = int(query.data.split("|")[1])
        allowed = query.from_user.id == owner_id
        if not allowed:
            try:
                m = await client.get_chat_member(query.message.chat.id, query.from_user.id)
                allowed = m.status.name in ("OWNER", "ADMINISTRATOR")
            except Exception:
                allowed = False
        if not allowed:
            return await query.answer(
                "Sirf playlist chalane wala ya admin close kar sakta hai.", show_alert=True
            )
        await query.message.delete()
    except Exception:
        traceback.print_exc()


# ---------------------------------------------------------------
# /butler command
# ---------------------------------------------------------------
@app.on_message(
    filters.command(["kirti"], prefixes=["/", "!", ".", ""]) & ~BANNED_USERS
)
async def kirti_command(client, message):
    try:
        text = message.text or ""
        slash = text.startswith(("/", "!", "."))
        arg = " ".join(message.command[1:]).strip()
        key = detect_mood(arg) if arg else None
        if not key:
            # bina "/" ke normal chat ("kirti kaisi ho") ko disturb mat karo
            if slash:
                return await message.reply_text(
                    _usage_text(),
                    parse_mode=ParseMode.HTML,
                    reply_markup=_close_markup(message.from_user.id),
                )
            return
        await _butler_play(message, key)
        message.stop_propagation()  # kirti_ai double reply na de
    except Exception:
        traceback.print_exc()


# ---------------------------------------------------------------
# Plain text: "Love songs play karo"
# group=8 -> kirti_ai (group=7) ke baad.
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
