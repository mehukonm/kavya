# ===========================================================
# ©️ 2025-26 All Rights Reserved by Purvi Bots (Im-Notcoder) 🚀
#
# This source code is under MIT License 📜
# ===========================================================

import inspect
import logging
import random

from pyrogram import enums
from pyrogram.types import InlineKeyboardButton

import config
from ShiviMusic import app

LOGGER = logging.getLogger(__name__)

# Check if the installed pyrogram/fork natively accepts these args
_PARAMS = inspect.signature(InlineKeyboardButton.__init__).parameters
_SUPPORTS_ICON = "icon_custom_emoji_id" in _PARAMS
_SUPPORTS_STYLE = "style" in _PARAMS

if not _SUPPORTS_STYLE:
    LOGGER.warning(
        "Installed pyrogram does not support button 'style'. "
        "Colours won't show. Fix: pip uninstall -y pyrogram && "
        "pip install -U kurigram"
    )
if not _SUPPORTS_ICON:
    LOGGER.warning(
        "Installed pyrogram does not support 'icon_custom_emoji_id'. "
        "Custom emoji icons won't show."
    )

# primary = blue, success = green, danger = red
_COLORS = ["primary", "success", "danger"]


def _style(value):
    """String ("primary"/"success"/"danger") ko enums.ButtonStyle me badalta hai
    (kurigram fork enum hi expect karta hai, plain string par error aa sakta hai)."""
    if value is None:
        return None
    button_style = getattr(enums, "ButtonStyle", None)
    if button_style is None:
        return value
    if isinstance(value, button_style):
        return value
    return getattr(button_style, str(value).upper(), None)


def _btn(
    text: str,
    icon_custom_emoji_id: str = None,
    style: str = None,
    **kwargs,
) -> InlineKeyboardButton:
    """Create an InlineKeyboardButton with custom emoji + colour support.

    style can be: "primary" (blue), "success" (green),
    "danger" (red) or "random".
    """
    if style == "random":
        style = random.choice(_COLORS)
    style = _style(style)

    extra = {}
    if icon_custom_emoji_id and _SUPPORTS_ICON:
        extra["icon_custom_emoji_id"] = str(icon_custom_emoji_id)
    if style and _SUPPORTS_STYLE:
        extra["style"] = style

    return InlineKeyboardButton(text=text, **extra, **kwargs)


# ===========================================================
# START PANEL
# ===========================================================

def start_panel(_):

    buttons = [
        [
            _btn(
                text=f"{_['S_B_1']}",
                url=f"https://t.me/{app.username}?startgroup=true",
                icon_custom_emoji_id="6285259654977036895",
                style="primary",
            ),
            _btn(
                text=f"{_['S_B_2']}",
                url=config.SUPPORT_CHAT,
                icon_custom_emoji_id="6280582160713786149",
                style="success",
            ),
        ],
    ]

    return buttons


# ===========================================================
# PRIVATE PANEL
# ===========================================================

def private_panel(_):

    buttons = [
        [
            _btn(
                text="✙ ʌᴅᴅ ϻє ɪη ʏσυʀ ɢʀσυᴘ ✙",
                url=f"https://t.me/{app.username}?startgroup=true",
                icon_custom_emoji_id="6285259654977036895",
                style="primary",
            )
        ],
        [
            _btn(
                text="˹ ❍ᴡηєʀ ˼",
                user_id=config.OWNER_ID,
                icon_custom_emoji_id="6280798188978840619",
                style="success",
            ),
            _btn(
                text="˹ sυᴘᴘσʀᴛ ˼",
                callback_data="support_info",
                icon_custom_emoji_id="6278234608899204440",
                style="success",
            ),
        ],
        [
            _btn(
                text="˹ ʜєʟᴘ ᴧηᴅ ᴄσϻϻᴧηᴅs ˼",
                callback_data="settings_back_helper",
                icon_custom_emoji_id="6282902589809894216",
                style="primary",
            )
        ],
    ]

    return buttons


# ===========================================================
# SUPPORT INFO PANEL (Support + Updates + Back)
# ===========================================================

def support_info_panel(_):

    buttons = [
        [
            _btn(
                text="˹ sυᴘᴘσʀᴛ ˼",
                url=config.SUPPORT_CHAT,
                icon_custom_emoji_id="6278234608899204440",
                style="primary",
            ),
            _btn(
                text="˹ υᴘᴅᴧᴛєs ˼",
                url=config.SUPPORT_CHANNEL,
                icon_custom_emoji_id="6280582160713786149",
                style="success",
            ),
        ],
        [
            _btn(
                text="⌯ ʙᴧᴄᴋ ⌯",
                callback_data="back_to_start",
                style="danger",
            )
        ],
    ]

    return buttons


# ===========================================================
# ©️ 2025-26 All Rights Reserved by Purvi Bots (Im-Notcoder)
#
# 🧑‍💻 Developer : t.me/TheSigmaCoder
# 🔗 Source link : GitHub.com/Im-Notcoder/Shivi-V2
# 📢 Telegram channel : t.me/Purvi_Bots
# ===========================================================
