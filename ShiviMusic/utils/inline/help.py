# ===========================================================
# ©️ 2025-26 All Rights Reserved by Purvi Bots (Im-Notcoder) 🚀
# 
# This source code is under MIT License 📜
# ❌ Unauthorized forking, importing, or using this code
#    without giving proper credit will result in legal action ⚠️
# 
# 📩 DM for permission : @TheSigmaCoder
# ===========================================================

import inspect
import logging
import random
from typing import Union

from pyrogram import enums
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from ShiviMusic import app

LOGGER = logging.getLogger(__name__)

# Check if the installed pyrogram/fork natively accepts these args
_PARAMS = inspect.signature(InlineKeyboardButton.__init__).parameters
_SUPPORTS_STYLE = "style" in _PARAMS

if not _SUPPORTS_STYLE:
    LOGGER.warning(
        "Installed pyrogram does not support button 'style'. "
        "Colours won't show. Fix: pip uninstall -y pyrogram && "
        "pip install -U kurigram"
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


def _btn(text: str, style: str = None, **kwargs) -> InlineKeyboardButton:
    """Create an InlineKeyboardButton with colour support.

    style can be: "primary" (blue), "success" (green),
    "danger" (red) or "random".
    """
    if style == "random":
        style = random.choice(_COLORS)
    style = _style(style)

    extra = {}
    if style and _SUPPORTS_STYLE:
        extra["style"] = style

    return InlineKeyboardButton(text=text, **extra, **kwargs)


def help_pannel(_, START: Union[bool, int] = None):
    # Close / Back = red
    first = [
        _btn(
            text=_["CLOSE_BUTTON"],
            callback_data="close",
            style="danger",
        )
    ]
    second = [
        _btn(
            text=_["BACK_BUTTON"],
            callback_data="settingsback_helper",
            style="danger",
        ),
    ]

    mark = second if START else first

    upl = InlineKeyboardMarkup(
        [
            # Row 1 = blue
            [
                _btn(
                    text=_["H_B_25"],
                    callback_data="help_callback hb1",
                    style="primary",
                ),
                _btn(
                    text=_["H_B_26"],
                    callback_data="help_callback hb2",
                    style="primary",
                ),
                _btn(
                    text=_["H_B_28"],
                    callback_data="help_callback hb3",
                    style="primary",
                ),
            ],
            # Row 2 = green
            [
                _btn(
                    text=_["H_B_27"],
                    callback_data="help_callback hb4",
                    style="success",
                ),
                _btn(
                    text=_["H_B_31"],
                    callback_data="help_callback hb5",
                    style="success",
                ),
                _btn(
                    text=_["H_B_29"],
                    callback_data="help_callback hb6",
                    style="success",
                ),
            ],
            # Row 3 = blue
            [
                _btn(
                    text=_["H_B_33"],
                    callback_data="help_callback hb7",
                    style="primary",
                ),
                _btn(
                    text=_["H_B_30"],
                    callback_data="help_callback hb8",
                    style="primary",
                ),
                _btn(
                    text=_["H_B_32"],
                    callback_data="help_callback hb9",
                    style="primary",
                ),
            ],
            # Row 4 = green
            [
                _btn(
                    text="• ᴀᴜᴛᴏ-ᴘʟᴀʏ •",
                    callback_data="help_callback hb10",
                    style="success",
                ),
                _btn(
                    text="• ᴛʜᴜᴍʙ •",
                    callback_data="help_callback hb12",
                    style="success",
                ),
                _btn(
                    text="• ᴘʟᴀʏ-ɪɴғᴏ •",
                    callback_data="help_callback hb11",
                    style="success",
                ),
            ],
            mark,
        ]
    )
    return upl


def help_back_markup(_):
    upl = InlineKeyboardMarkup(
        [
            [
                _btn(
                    text=_["BACK_BUTTON"],
                    callback_data="settings_back_helper",
                    style="danger",
                ),
            ]
        ]
    )
    return upl


def private_help_panel(_):
    buttons = [
        [
            _btn(
                text=_["S_B_4"],
                url=f"https://t.me/{app.username}?start=help",
                style="primary",
            ),
        ],
    ]
    return buttons


# ===========================================================
# ©️ 2025-26 All Rights Reserved by Purvi Bots (Im-Notcoder) 😎
# 
# 🧑‍💻 Developer : t.me/TheSigmaCoder
# 🔗 Source link : GitHub.com/Im-Notcoder/Shivi-V2
# 📢 Telegram channel : t.me/Purvi_Bots
# ===========================================================
