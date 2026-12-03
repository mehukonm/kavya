import html

from pyrogram.enums import ParseMode
from pyrogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQueryResultArticle,
    InputTextMessageContent,
    Message,
)

import config
from ShiviMusic import app

# Native coloured button. Purana pyrogram/kurigram ho to
# automatic plain button use hoga -> bot crash nahi hoga.
try:
    from pyrogram.enums import ButtonStyle

    _BLUE = ButtonStyle.PRIMARY
    _GREEN = ButtonStyle.SUCCESS
except Exception:
    _BLUE = _GREEN = None


# Support group ka link config.py se aayega
SUPPORT_URL = (
    getattr(config, "SUPPORT_CHAT", None)
    or getattr(config, "SUPPORT_GROUP", None)
    or "https://t.me/kirti_bots"
)


# ==========================================================
# ɢᴜєꜱᴛ ᴍєꜱꜱᴀɢє
# ==========================================================

ADD_ME_PROMO_TEXT = (
    "❖ <a href=\"https://t.me/{username}\">{name} ♪</a> — "
    "<b>ʏᴏᴜʀ ᴘʀєᴍɪᴜᴍ ᴍᴜꜱɪᴄ ꜱᴛʀєᴀᴍєʀ ʙᴏᴛ 🍂</b>\n\n"

    "<blockquote>"
    "<b>▸ ꜰᴀꜱᴛ  • ʟᴀɢ  ꜰʀєє  • ɴᴏ  ᴀᴅꜱ 🍂</b>\n"
    "<b>▸ ᴀᴜᴛᴏ-ᴘʟᴀʏ  • ᴀᴜᴅɪᴏ  • ᴠɪᴅєᴏ 🎥</b>\n"
    "<b>▸ ʜᴅ ꜱᴏᴜɴᴅ  • 24/7 ꜱᴛᴀʙʟє ᴘʟᴀʏʙᴀᴄᴋ 🎧</b>"
    "</blockquote>\n\n"

    "<blockquote>"
    "<b>✦ ꜰєᴀᴛᴜʀєꜱ</b>\n"
    "<b>▸ ᴍᴏᴏᴅ ꜱᴏɴɢꜱ : ꜱᴀᴅ, ʟᴏᴠє, ᴘᴀʀᴛʏ, ʙʜᴀᴋᴛɪ 🎭</b>\n"
    "<b>▸ ʙʜᴏᴊᴘᴜʀɪ, ʜᴀʀʏᴀɴᴠɪ, ʜɪᴘ ʜᴏᴘ, ʟᴏꜰɪ 🔥</b>\n"
    "<b>▸ ᴀɪ ᴍᴜꜱɪᴄ ʙᴜᴛʟєʀ ꜱє ᴀᴜᴛᴏ ᴘʟᴀʏʟɪꜱᴛ 🎩</b>\n"
    "<b>▸ Qᴜєᴜє, ꜱᴋɪᴘ, ꜱєєᴋ ᴀᴜʀ ʟᴏᴏᴘ ᴄᴏɴᴛʀᴏʟ ⚡</b>"
    "</blockquote>\n\n"

    "<blockquote>"
    "<b>✦ ᴋᴀɪꜱє ᴜꜱє ᴋᴀʀєɪɴ</b>\n"
    "<b>1. ʙᴏᴛ ᴋᴏ ɢʀᴏᴜᴘ ᴍєɪɴ ᴀᴅᴅ ᴋᴀʀᴏ</b>\n"
    "<b>2. ᴀᴅᴍɪɴ ʙᴀɴᴀᴏ ᴀᴜʀ ᴠᴏɪᴄє ᴄʜᴀᴛ ᴏɴ ᴋᴀʀᴏ</b>\n"
    "<b>3.</b> <code>/play</code> <b>ꜱᴏɴɢ ɴᴀᴍє ʟɪᴋʜᴏ</b>"
    "</blockquote>\n\n"

    "<b>◼️ ᴀᴅᴅ</b> "
    "<a href=\"https://t.me/{username}\">{name} ♪</a> "
    "<b>ᴛᴏ ʏᴏᴜʀ ɢʀᴏᴜᴘ  & єɴᴊᴏʏ ʜɪɢʜ ǫᴜᴀʟɪᴛʏ ꜱᴏɴɢ ❄️</b>"
)


# ==========================================================
# ʙᴜᴛᴛᴏɴꜱ
# ==========================================================

def _button(text: str, url: str, style=None) -> InlineKeyboardButton:
    if style is not None:
        try:
            return InlineKeyboardButton(text=text, url=url, style=style)
        except TypeError:  # style support nahi -> plain button
            pass
    return InlineKeyboardButton(text=text, url=url)


def _add_me_markup(username: str):
    return InlineKeyboardMarkup(
        [
            [
                _button(
                    "✙ ᴀᴅᴅ ᴍє ɪɴ ʏᴏᴜʀ ɢʀᴏᴜᴘ ✙",
                    f"https://t.me/{username}?startgroup=true",
                    _GREEN,
                )
            ],
            [
                _button("• ʜєʟᴘ •", f"https://t.me/{username}?start=help", _BLUE),
                _button("• ꜱᴜᴘᴘᴏʀᴛ •", SUPPORT_URL, _BLUE),
            ],
        ]
    )


# ==========================================================
# ɢᴜєꜱᴛ ᴍᴏᴅє
# ==========================================================

@app.on_guest_message()
async def guest_username_mention(_, message: Message):

    guest_query_id = getattr(
        message,
        "guest_query_id",
        None,
    )

    if not guest_query_id:
        return

    try:

        me = await app.get_me()

        # Full bot name
        name = me.first_name or "Music Bot"

        if me.last_name:
            name = f"{name} {me.last_name}"

        # Bot username
        username = me.username

        if not username:
            return

        promo_text = ADD_ME_PROMO_TEXT.format(
            name=html.escape(name),
            username=username,
        )

        keyboard = _add_me_markup(username)

        result = InlineQueryResultArticle(
            title="❖ ᴍᴜꜱɪᴄ ʙᴏᴛ ♪",
            description=f"@{username} • ᴀᴅᴅ ᴍє ༭ ɪɴ ʏᴏᴜʀ ɢʀᴏᴜᴘ 🎶",
            thumb_url="https://files.catbox.moe/qv2ob4.jpg",

            input_message_content=InputTextMessageContent(
                message_text=promo_text,
                parse_mode=ParseMode.HTML,
                disable_web_page_preview=True,
            ),

            reply_markup=keyboard,
        )

        await app.answer_guest_query(
            guest_query_id,
            result=result,
        )

    except Exception as e:

        print(
            f"Guest Mode Error: {type(e).__name__}: {e}"
        )
