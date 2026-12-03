# ===========================================================
# 🎭 MUSIC MOOD RADIO (AUTOPLAY STYLE)
#
# Categories : Sad 😢 | Romantic 🌹 | Love ❤️ | Party 🎉 | Bhakti 🙏 |
#              Bhojpuri 🎤 | Sadabahar 📻 | Haryanvi 🔥 |
#              Harendra Nagar 🎙 | Hip Hop 🧢 | Lofi 🎧
#
#   /mood               -> open mood selection panel
#   /mood sad           -> directly start Sad mood radio
#   /mood feeling sad   -> detect mood from text and start playing
#   /moodstop           -> stop mood auto-queue
# ===========================================================

import asyncio
import random
import re
import traceback

from pyrogram import StopPropagation, filters
from pyrogram.enums import ParseMode
from pyrogram.types import InlineKeyboardMarkup

import config
from ShiviMusic import app
from ShiviMusic.misc import db
from ShiviMusic.plugins.play.recommend import _play_vidid
from ShiviMusic.utils.formatters import time_to_seconds
from ShiviMusic.utils.recommend import (
    _BLUE,
    _RED,
    _btn,
    _search_many,
    _unique_songs,
)
from config import BANNED_USERS

MIN_SEC = 60  # skip shorts/reels under 1 minute
_SEEN_LIMIT = 200
_WATCH_INTERVAL = 8  # seconds

# ---------------------------------------------------------------
# Mood data: label, emoji, YouTube search queries, detection keywords
# ---------------------------------------------------------------
MOODS = {
    "sad": {
        "emoji": "😢",
        "label": "sᴀᴅ",
        "queries": [
            "sad hindi songs",
            "dard bhare gaane hindi",
            "heartbreak songs hindi",
            "bewafa sad songs",
            "arijit singh sad songs",
            "emotional hindi songs",
            "breakup songs hindi",
        ],
        "max_min": 10,
        "words": (
            "sad", "udaas", "udas", "dukhi", "dukh", "dard", "dard bhare", "rona", "ro raha",
            "ro rahi", "toot", "tut gaya", "breakup", "heartbreak", "bewafa", "bewafai",
            "alone", "akela", "akeli", "tanha", "cry", "depressed", "yaad aa rahi",
            "उदास", "दुखी", "दर्द", "रोना", "टूट", "बेवफा", "अकेला", "अकेली", "तन्हा",
        ),
    },
    "romantic": {
        "emoji": "🌹",
        "label": "ʀᴏᴍᴀɴᴛɪᴄ",
        "queries": [
            "romantic hindi songs",
            "bollywood romantic songs",
            "arijit singh romantic songs",
            "romantic songs for couples hindi",
            "atif aslam romantic songs",
            "soft romantic hindi songs",
            "jubin nautiyal romantic songs",
        ],
        "max_min": 10,
        "words": (
            "romantic", "romance", "romantik", "date", "candle", "couple", "valentine",
            "dinner", "baarish", "barish", "rain", "mausam", "intezaar", "intezar",
            "रोमांटिक", "बारिश", "मौसम", "इंतज़ार", "इंतजार",
        ),
    },
    "love": {
        "emoji": "❤️",
        "label": "ʟᴏᴠᴇ",
        "queries": [
            "love songs hindi",
            "pyar bhare gaane",
            "hindi love songs 2024",
            "new love songs bollywood",
            "prem geet hindi",
            "tum hi ho love songs",
            "punjabi love songs",
        ],
        "max_min": 10,
        "words": (
            "love", "pyar", "pyaar", "pyar hua", "mohabbat", "ishq", "ishk", "dil", "dilbar",
            "crush", "gf", "bf", "girlfriend", "boyfriend", "jaan", "sanam", "mehboob",
            "प्यार", "प्रेम", "इश्क", "मोहब्बत", "दिल", "जान", "सनम",
        ),
    },
    "party": {
        "emoji": "🎉",
        "label": "ᴘᴀʀᴛʏ",
        "queries": [
            "party songs hindi",
            "bollywood party songs",
            "punjabi party songs",
            "dance songs hindi",
            "badshah party songs",
            "club songs hindi",
            "wedding dance songs bollywood",
        ],
        "max_min": 8,
        "words": (
            "party", "dance", "naach", "nach", "nachna", "dj", "masti", "mast", "dhamaal",
            "dhamaka", "club", "shaadi", "wedding", "baraat", "birthday", "celebrate",
            "enjoy", "khushi", "happy", "josh", "energy",
            "पार्टी", "डांस", "नाच", "मस्ती", "धमाल", "शादी", "बारात", "जश्न", "खुश",
        ),
    },
    "bhakti": {
        "emoji": "🙏",
        "label": "ʙʜᴀᴋᴛɪ",
        "queries": [
            "bhakti songs hindi",
            "bhajan hindi",
            "shiv bhajan",
            "krishna bhajan",
            "hanuman bhajan",
            "ram bhajan",
            "durga mata bhajan",
            "ganesh bhajan aarti",
        ],
        "max_min": 15,
        "words": (
            "bhakti", "bhajan", "bhagwan", "bhagwaan", "god", "ram", "shiv", "shiva", "krishna",
            "kanha", "hanuman", "durga", "mata", "ganesh", "sai", "aarti", "mandir", "pooja",
            "puja", "devotional", "jai", "mahadev", "bholenath", "navratri",
            "भक्ति", "भजन", "भगवान", "राम", "शिव", "कृष्ण", "हनुमान", "दुर्गा", "माता",
            "गणेश", "आरती", "मंदिर", "पूजा", "जय", "महादेव", "भोलेनाथ",
        ),
    },
    "bhojpuri": {
        "emoji": "🎤",
        "label": "ʙʜᴏᴊᴘᴜʀɪ",
        "queries": [
            "bhojpuri songs",
            "new bhojpuri songs",
            "bhojpuri hit songs",
            "pawan singh bhojpuri songs",
            "khesari lal yadav bhojpuri songs",
            "neelkamal singh bhojpuri songs",
            "bhojpuri dj songs",
            "bhojpuri romantic songs",
        ],
        "max_min": 10,
        "words": (
            "bhojpuri", "bhojpuriya", "bhojpuri song", "pawan singh", "khesari", "khesari lal",
            "neelkamal", "arvind akela", "kallu", "ritesh pandey", "pramod premi", "dinesh lal",
            "bihari", "purvanchali", "chhath", "chhathi maiya",
            "भोजपुरी", "पवन सिंह", "खेसारी", "नीलकमल", "बिहारी", "छठ",
        ),
    },
    "sadabahar": {
        "emoji": "📻",
        "label": "sᴀᴅᴀʙᴀʜᴀʀ",
        "queries": [
            "sadabahar hindi songs",
            "old hindi songs",
            "kishore kumar hit songs",
            "lata mangeshkar hit songs",
            "mohammed rafi hit songs",
            "mukesh old songs",
            "90s hindi evergreen songs",
        ],
        "max_min": 10,
        "words": (
            "sadabahar", "sadabahaar", "evergreen", "purane", "purana", "old", "old is gold",
            "retro", "90s", "kishore", "lata", "rafi", "mukesh",
            "सदाबहार", "पुराने", "पुराना", "किशोर", "लता", "रफ़ी", "रफी",
        ),
    },
    "haryanvi": {
        "emoji": "🔥",
        "label": "ʜᴀʀʏᴀɴᴠɪ",
        "queries": [
            "haryanvi songs",
            "new haryanvi songs",
            "haryanvi hit songs",
            "sapna choudhary songs",
            "gulzaar chhaniwala songs",
            "renuka panwar songs",
            "haryanvi dj songs",
        ],
        "max_min": 10,
        "words": (
            "haryanvi", "haryana", "haryanavi", "sapna choudhary", "gulzaar chhaniwala",
            "renuka panwar", "ragni", "हरियाणवी", "हरियाणा", "रागनी",
        ),
    },
    "harendra": {
        "emoji": "🎙",
        "label": "ʜᴀʀᴇɴᴅʀᴀ ɴᴀɢᴀʀ",
        "queries": [
            "harendra nagar songs",
            "harendra nagar new song",
            "harendra nagar hit songs",
            "harendra nagar gurjar rasiya",
        ],
        "max_min": 15,
        "words": (
            "harendra", "harendra nagar", "harender nagar", "हरेंद्र नागर", "हरेन्द्र नागर",
        ),
    },
    "hiphop": {
        "emoji": "🧢",
        "label": "ʜɪᴘ ʜᴏᴘ",
        "queries": [
            "hindi hip hop songs",
            "desi hip hop",
            "indian rap songs",
            "punjabi hip hop songs",
            "divine rap songs",
            "emiway bantai songs",
            "mc stan songs",
        ],
        "max_min": 10,
        "words": (
            "hiphop", "hip hop", "hip-hop", "rap", "rapper", "desi hip hop",
            "divine", "emiway", "mc stan", "हिप हॉप", "रैप",
        ),
    },
    "lofi": {
        "emoji": "🎧",
        "label": "ʟᴏғɪ",
        "queries": [
            "hindi lofi songs",
            "bollywood lofi songs",
            "lofi slowed reverb hindi",
            "arijit singh lofi",
            "punjabi lofi songs",
            "romantic lofi hindi",
        ],
        "max_min": 10,
        "words": (
            "lofi", "lo-fi", "lo fi", "slowed", "reverb", "chill", "relax", "sukoon",
            "लोफी", "लो-फाई", "सुकून",
        ),
    },
}

_DETECT_ORDER = (
    "harendra", "lofi", "hiphop", "bhojpuri", "haryanvi",
    "sadabahar", "bhakti", "party", "sad", "romantic", "love",
)
# ---------------------------------------------------------------
# State & Helpers
# ---------------------------------------------------------------
_SEEN: dict = {}          # (chat_id, mood) -> [vidid, ...]
_LOCKS: dict = {}         # chat_id -> asyncio.Lock
_ACTIVE_MOOD: dict = {}   # chat_id -> mood key
_WATCHERS: dict = {}      # chat_id -> asyncio.Task


class _FakeCQ:
    """Wraps a Message like a CallbackQuery so _play_vidid works from commands and background tasks."""

    def __init__(self, message, from_user=None):
        self.message = message
        self.from_user = from_user or message.from_user
        self.data = ""

    async def answer(self, *args, **kwargs):
        return None


def _has_word(text: str, w: str) -> bool:
    if w.isascii():
        return re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", text) is not None
    return w in text


def detect_mood(text: str):
    text = (text or "").lower().strip()
    if not text:
        return None
    for key in MOODS:
        if text == key:
            return key
    best, best_score = None, 0
    for key in _DETECT_ORDER:
        score = sum(1 for w in MOODS[key]["words"] if _has_word(text, w))
        if score > best_score:
            best, best_score = key, score
    return best


def _seen(chat_id: int, key: str) -> list:
    return _SEEN.setdefault((chat_id, key), [])


def _mark_seen(chat_id: int, key: str, tracks: list):
    lst = _seen(chat_id, key)
    lst.extend(t["vidid"] for t in tracks)
    del lst[:-_SEEN_LIMIT]


def _duration_ok(track: dict, max_min: int) -> bool:
    try:
        sec = time_to_seconds(track["duration_min"])
    except Exception:
        return False
    if sec < MIN_SEC or sec > max_min * 60:
        return False
    return sec <= getattr(config, "DURATION_LIMIT", 10**9)


async def fetch_mood_tracks(chat_id: int, key: str, count: int = 2) -> list:
    data = MOODS[key]
    queries = random.sample(data["queries"], k=min(3, len(data["queries"])))
    pool = await _search_many(queries, None)
    pool = [t for t in pool if _duration_ok(t, data["max_min"])]
    pool = _unique_songs(pool)

    seen = set(_seen(chat_id, key))
    fresh = [t for t in pool if t["vidid"] not in seen]
    if len(fresh) < count:
        _SEEN.pop((chat_id, key), None)
        fresh = pool
    head = fresh[: max(count * 4, 10)]
    random.shuffle(head)
    return head[:count]


def _stop_watcher(chat_id: int):
    _ACTIVE_MOOD.pop(chat_id, None)
    task = _WATCHERS.pop(chat_id, None)
    if task and not task.done():
        task.cancel()


async def _mood_watcher(chat_id: int, key: str, fake_cq: _FakeCQ):
    """Keeps 1 upcoming song ready in the queue, just like autoplay."""
    req_name = f"Mood - {MOODS[key]['label']}"
    try:
        while _ACTIVE_MOOD.get(chat_id) == key:
            await asyncio.sleep(_WATCH_INTERVAL)
            if _ACTIVE_MOOD.get(chat_id) != key:
                break

            queue = db.get(chat_id)
            if not queue:
                # Playback stopped/ended -> automatically turn off mood radio
                _ACTIVE_MOOD.pop(chat_id, None)
                break

            # When only the currently playing track is in queue, add the next mood track
            if len(queue) == 1:
                tracks = await fetch_mood_tracks(chat_id, key, count=1)
                if tracks and _ACTIVE_MOOD.get(chat_id) == key:
                    _mark_seen(chat_id, key, tracks)
                    try:
                        await _play_vidid(fake_cq, tracks[0]["vidid"], req_name)
                    except Exception:
                        traceback.print_exc()
    except asyncio.CancelledError:
        pass
    except Exception:
        traceback.print_exc()
    finally:
        if _WATCHERS.get(chat_id) is asyncio.current_task():
            _WATCHERS.pop(chat_id, None)


async def _start_mood_radio(chat_id: int, key: str, cq_or_msg, status_msg):
    """Plays a song from the selected mood immediately and starts the auto-next watcher."""
    _stop_watcher(chat_id)
    tracks = await fetch_mood_tracks(chat_id, key, count=2)
    if not tracks:
        await _edit(
            status_msg,
            "<b>❌ ɴᴏ sᴏɴɢs ғᴏᴜɴᴅ ʀɪɢʜᴛ ɴᴏᴡ, ᴘʟᴇᴀsᴇ ᴛʀʏ ᴀɢᴀɪɴ.</b>",
            moods_markup(),
        )
        return False

    _mark_seen(chat_id, key, tracks)
    _ACTIVE_MOOD[chat_id] = key
    req_name = f"Mood - {MOODS[key]['label']}"

    fake_cq = cq_or_msg if hasattr(cq_or_msg, "message") else _FakeCQ(cq_or_msg)
    bg_cq = _FakeCQ(fake_cq.message, fake_cq.from_user)

    # Play 1st song immediately
    await _play_vidid(fake_cq, tracks[0]["vidid"], req_name)

    # Queue 2nd song right away so /skip immediately plays the next mood track
    if len(tracks) > 1 and _ACTIVE_MOOD.get(chat_id) == key:
        await asyncio.sleep(1.5)
        try:
            await _play_vidid(bg_cq, tracks[1]["vidid"], req_name)
        except Exception:
            traceback.print_exc()

    # Start background auto-refill watcher
    _WATCHERS[chat_id] = asyncio.create_task(_mood_watcher(chat_id, key, bg_cq))

    await _edit(status_msg, active_text(key), active_markup())
    return True


# ---------------------------------------------------------------
# UI
# ---------------------------------------------------------------
def moods_text(detected: str = None) -> str:
    line = ""
    if detected:
        d = MOODS[detected]
        line = f"\n<b>🎯 ᴅᴇᴛᴇᴄᴛᴇᴅ ᴍᴏᴏᴅ :</b> <code>{d['emoji']} {d['label']}</code>\n"
    return (
        "<b>❖ ᴍᴜsɪᴄ ᴍᴏᴏᴅ ʀᴀᴅɪᴏ</b>\n"
        "<blockquote>"
        "<b>🎭 ᴄʜᴏᴏsᴇ ᴀ ᴍᴏᴏᴅ — ʀᴇʟᴀᴛᴇᴅ sᴏɴɢs ᴡɪʟʟ ᴘʟᴀʏ ᴀᴜᴛᴏᴍᴀᴛɪᴄᴀʟʟʏ</b>"
        f"{line}"
        "</blockquote>"
    )


def moods_markup() -> InlineKeyboardMarkup:
    def b(k):
        d = MOODS[k]
        return _btn(f"{d['emoji']} {d['label']}", f"MoodPick {k}", _BLUE)

    return InlineKeyboardMarkup(
        [
            [b("sad"), b("romantic")],
            [b("love"), b("party")],
            [b("bhakti"), b("bhojpuri")],
            [b("sadabahar"), b("haryanvi")],
            [b("harendra")],
            [b("hiphop"), b("lofi")],
            [_btn("ᴄʟᴏsᴇ", "close", _RED)],
        ]
    )


def active_text(key: str) -> str:
    d = MOODS[key]
    return (
        f"<b>{d['emoji']} {d['label']} ᴍᴏᴏᴅ ʀᴀᴅɪᴏ ᴏɴ</b>\n"
        "<blockquote>"
        "<b>🎶 sᴏɴɢs ғʀᴏᴍ ᴛʜɪs ᴍᴏᴏᴅ ᴡɪʟʟ ᴋᴇᴇᴘ ᴘʟᴀʏɪɴɢ ᴀᴜᴛᴏᴍᴀᴛɪᴄᴀʟʟʏ.</b>\n"
        "<b>⏭ ᴜsɪɴɢ /skip ᴡɪʟʟ ᴀʟsᴏ ᴘʟᴀʏ ᴛʜᴇ ɴᴇxᴛ sᴏɴɢ ғʀᴏᴍ ᴛʜɪs ᴍᴏᴏᴅ.</b>"
        "</blockquote>"
    )


def active_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                _btn("⬅ ᴄʜᴀɴɢᴇ ᴍᴏᴏᴅ", "MoodMenu", _BLUE),
                _btn("🛑 sᴛᴏᴘ ᴍᴏᴏᴅ", "MoodStop", _RED),
            ],
            [_btn("ᴄʟᴏsᴇ", "close", _RED)],
        ]
    )


async def _edit(msg, text: str, markup):
    await msg.edit_text(text, reply_markup=markup, parse_mode=ParseMode.HTML)


# ---------------------------------------------------------------
# Commands
# ---------------------------------------------------------------
@app.on_message(filters.command(["mood", "moods"]) & ~BANNED_USERS)
async def mood_command(client, message):
    try:
        arg = " ".join(message.command[1:]).strip()
        key = detect_mood(arg) if arg else None
        if arg and not key:
            return await message.reply_text(
                moods_text() + "\n<i>ᴄᴏᴜʟᴅɴ'ᴛ ᴅᴇᴛᴇᴄᴛ ᴍᴏᴏᴅ, ᴘʟᴇᴀsᴇ sᴇʟᴇᴄᴛ ʙᴇʟᴏᴡ 👇</i>",
                reply_markup=moods_markup(),
                parse_mode=ParseMode.HTML,
            )
        if not key:
            return await message.reply_text(
                moods_text(), reply_markup=moods_markup(), parse_mode=ParseMode.HTML
            )

        mystic = await message.reply_text(
            f"<b>{MOODS[key]['emoji']} sᴛᴀʀᴛɪɴɢ {MOODS[key]['label']} ᴍᴏᴏᴅ ʀᴀᴅɪᴏ...</b>",
            parse_mode=ParseMode.HTML,
        )
        lock = _LOCKS.setdefault(message.chat.id, asyncio.Lock())
        async with lock:
            await _start_mood_radio(message.chat.id, key, message, mystic)
    except Exception:
        traceback.print_exc()


@app.on_message(filters.command(["moodstop", "stopmood"]) & ~BANNED_USERS)
async def mood_stop_command(client, message):
    chat_id = message.chat.id
    if chat_id not in _ACTIVE_MOOD:
        return await message.reply_text(
            "<b>ℹ️ ɴᴏ ᴍᴏᴏᴅ ʀᴀᴅɪᴏ ɪs ᴄᴜʀʀᴇɴᴛʟʏ ᴀᴄᴛɪᴠᴇ.</b>",
            parse_mode=ParseMode.HTML,
        )
    _stop_watcher(chat_id)
    await message.reply_text(
        "<b>🛑 ᴍᴏᴏᴅ ʀᴀᴅɪᴏ ʜᴀs ʙᴇᴇɴ sᴛᴏᴘᴘᴇᴅ.</b>",
        parse_mode=ParseMode.HTML,
    )


# ---------------------------------------------------------------
# Buttons
# ---------------------------------------------------------------
@app.on_callback_query(filters.regex(r"^MoodMenu$") & ~BANNED_USERS, group=-1)
async def mood_menu(client, cq):
    try:
        await cq.answer()
        await _edit(cq.message, moods_text(), moods_markup())
    except Exception:
        traceback.print_exc()
    raise StopPropagation


@app.on_callback_query(filters.regex(r"^MoodPick \w+$") & ~BANNED_USERS, group=-1)
async def mood_pick(client, cq):
    msg = cq.message
    try:
        key = cq.data.split(None, 1)[1].strip()
        if key not in MOODS:
            return await cq.answer("❌ ɪɴᴠᴀʟɪᴅ ᴍᴏᴏᴅ", show_alert=True)

        chat_id = msg.chat.id
        lock = _LOCKS.setdefault(chat_id, asyncio.Lock())
        if lock.locked():
            return await cq.answer("⏳ ʟᴏᴀᴅɪɴɢ, ᴘʟᴇᴀsᴇ ᴡᴀɪᴛ...")

        async with lock:
            await cq.answer(f"{MOODS[key]['emoji']} sᴛᴀʀᴛɪɴɢ {MOODS[key]['label']} ᴍᴏᴏᴅ...")
            try:
                await _edit(
                    msg,
                    f"<b>{MOODS[key]['emoji']} ᴘʟᴀʏɪɴɢ {MOODS[key]['label']} ᴍᴏᴏᴅ sᴏɴɢ...</b>",
                    msg.reply_markup,
                )
            except Exception:
                pass
            await _start_mood_radio(chat_id, key, cq, msg)
    except Exception:
        traceback.print_exc()
    raise StopPropagation


@app.on_callback_query(filters.regex(r"^MoodStop$") & ~BANNED_USERS, group=-1)
async def mood_stop_cb(client, cq):
    try:
        _stop_watcher(cq.message.chat.id)
        await cq.answer("🛑 ᴍᴏᴏᴅ ʀᴀᴅɪᴏ sᴛᴏᴘᴘᴇᴅ")
        await _edit(cq.message, moods_text(), moods_markup())
    except Exception:
        traceback.print_exc()
    raise StopPropagation
