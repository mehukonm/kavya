import math
import random
from pyrogram import enums
from pyrogram.enums import ButtonStyle
from pyrogram.types import InlineKeyboardButton
from ShiviMusic.utils.formatters import time_to_seconds
import config
from ShiviMusic import app

# Fixed colours (random hataya, taaki timer edit hone par colour na badle)
BLUE = enums.ButtonStyle.PRIMARY
GREEN = enums.ButtonStyle.SUCCESS
RED = enums.ButtonStyle.DANGER

STYLES = [BLUE, GREEN, RED]


def track_markup(_, videoid, user_id, channel, fplay):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
                style=BLUE,
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
                style=GREEN,
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
                style=RED,
            )
        ],
    ]
    return buttons


def _progress_bar(played_sec, duration_sec, size=12):
    ratio = (played_sec / duration_sec) if duration_sec else 0
    pos = min(size - 1, max(0, int(ratio * size)))
    return "─" * pos + "▷" + "─" * (size - 1 - pos)


def _seek_row(chat_id):
    """20 second aage / peeche ke buttons."""
    return [
        InlineKeyboardButton(
            text="◁◁ 20s",
            callback_data=f"SEEK back|{chat_id}",
            style=BLUE,
        ),
        InlineKeyboardButton(
            text="20s ▷▷",
            callback_data=f"SEEK fwd|{chat_id}",
            style=BLUE,
        ),
    ]


def _owner_support_row():
    """Owner + Support buttons (links ke saath)."""
    return [
        InlineKeyboardButton(
            text="˹ ❍ᴡηєʀ ˼",
            url=f"tg://user?id={config.OWNER_ID}",
            style=GREEN,
        ),
        InlineKeyboardButton(
            text="˹ sυᴘᴘσʀᴛ ˼",
            url=config.SUPPORT_CHAT,
            style=BLUE,
        ),
    ]


def _control_rows(chat_id, style=BLUE):
    return [
        InlineKeyboardButton(text="▷", callback_data=f"ADMIN Resume|{chat_id}", style=style),
        InlineKeyboardButton(text="II", callback_data=f"ADMIN Pause|{chat_id}", style=style),
        InlineKeyboardButton(
            text="➕",
            url=f"https://t.me/{app.username}?startgroup=true",
            style=GREEN,
        ),
        InlineKeyboardButton(text="‣‣I", callback_data=f"ADMIN Skip|{chat_id}", style=style),
        InlineKeyboardButton(text="▢", callback_data=f"ADMIN Stop|{chat_id}", style=RED),
    ]


def stream_markup_timer(_, chat_id, played, dur):
    played_sec = time_to_seconds(played)
    duration_sec = time_to_seconds(dur)
    bar = _progress_bar(played_sec, duration_sec)

    buttons = [
        [
            InlineKeyboardButton(
                text=f"{played} {bar} {dur}",
                callback_data="api_status",
                style=GREEN,
            ),
        ],
        _control_rows(chat_id),
        _seek_row(chat_id),
        _owner_support_row(),
        [
            InlineKeyboardButton(text=_["CLOSE_BUTTON"], callback_data="close", style=RED),
        ],
    ]
    return buttons


def stream_markup(_, chat_id):
    buttons = [
        _control_rows(chat_id),
        _seek_row(chat_id),
        _owner_support_row(),
        [
            InlineKeyboardButton(text=_["CLOSE_BUTTON"], callback_data="close", style=RED),
        ],
    ]
    return buttons


def playlist_markup(_, videoid, user_id, ptype, channel, fplay):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"ShiviPlaylists {videoid}|{user_id}|{ptype}|a|{channel}|{fplay}",
                style=BLUE,
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"ShiviPlaylists {videoid}|{user_id}|{ptype}|v|{channel}|{fplay}",
                style=GREEN,
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
                style=RED,
            ),
        ],
    ]
    return buttons


def livestream_markup(_, videoid, user_id, mode, channel, fplay):
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_3"],
                callback_data=f"LiveStream {videoid}|{user_id}|{mode}|{channel}|{fplay}",
                style=BLUE,
            ),
        ],
        [
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {videoid}|{user_id}",
                style=RED,
            ),
        ],
    ]
    return buttons


def slider_markup(_, videoid, user_id, query, query_type, channel, fplay):
    query = f"{query[:20]}"
    buttons = [
        [
            InlineKeyboardButton(
                text=_["P_B_1"],
                callback_data=f"MusicStream {videoid}|{user_id}|a|{channel}|{fplay}",
                style=BLUE,
            ),
            InlineKeyboardButton(
                text=_["P_B_2"],
                callback_data=f"MusicStream {videoid}|{user_id}|v|{channel}|{fplay}",
                style=GREEN,
            ),
        ],
        [
            InlineKeyboardButton(
                text="◁",
                callback_data=f"slider B|{query_type}|{query}|{user_id}|{channel}|{fplay}",
                style=GREEN,
            ),
            InlineKeyboardButton(
                text=_["CLOSE_BUTTON"],
                callback_data=f"forceclose {query}|{user_id}",
                style=RED,
            ),
            InlineKeyboardButton(
                text="▷",
                callback_data=f"slider F|{query_type}|{query}|{user_id}|{channel}|{fplay}",
                style=GREEN,
            ),
        ],
    ]
    return buttons


def incoming_markup(_, videoid, user_id, channel, fplay, video=False, query=None, query_type=0):
    """Screenshot-style card buttons: PLAY (red) + CLOSE (blue).
    If `query` is given (search mode) a green ◁ ▷ row is added for next/previous result."""
    mode = "v" if video else "a"
    buttons = [
        [
            InlineKeyboardButton(
                text=_["INC_PLAY"],
                callback_data=f"MusicStream {videoid}|{user_id}|{mode}|{channel}|{fplay}",
                style=RED,
            ),
            InlineKeyboardButton(
                text=_["INC_CLOSE"],
                callback_data=f"forceclose {videoid}|{user_id}",
                style=BLUE,
            ),
        ]
    ]
    if query:
        q = f"{query[:20]}"
        buttons.append(
            [
                InlineKeyboardButton(
                    text="◁",
                    callback_data=f"slider B|{query_type}|{q}|{user_id}|{channel}|{fplay}",
                    style=GREEN,
                ),
                InlineKeyboardButton(
                    text="▷",
                    callback_data=f"slider F|{query_type}|{q}|{user_id}|{channel}|{fplay}",
                    style=GREEN,
                ),
            ]
        )
    return buttons
