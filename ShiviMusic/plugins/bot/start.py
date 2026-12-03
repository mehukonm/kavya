# =======================================================
# ©️ 2025-26 All Rights Reserved by Purvi Bots (Im-Notcoder) 🚀
#
# This source code is under MIT License 📜
# Unauthorized forking, importing, or using this code
# without giving proper credit will result in legal action ⚠️
#
# 📩 DM for permission : @TheSigmaCoder
# =======================================================

import time
import random
import asyncio
import traceback

from pyrogram import enums, filters
from pyrogram.enums import ChatType
from pyrogram.types import (
    ChatJoinRequest,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Message,
)
from py_yt import VideosSearch

import config

from ShiviMusic import app
from ShiviMusic.misc import _boot_
from ShiviMusic.plugins.sudo.sudoers import sudoers_list
from ShiviMusic.utils.database import (
    get_served_chats,
    get_served_users,
    add_served_chat,
    add_served_user,
    blacklisted_chats,
    get_lang,
    is_banned_user,
    is_on_off,
)
from ShiviMusic.utils.decorators.language import LanguageStart
from ShiviMusic.utils.formatters import get_readable_time
from ShiviMusic.utils.inline import (
    help_pannel,
    private_panel,
    start_panel,
    support_info_panel,
)
from config import BANNED_USERS
from strings import get_string


shivi_PIC = [
    "https://files.catbox.moe/4ojtc4.jpg",
    "https://files.catbox.moe/30wg78.jpg",
    "https://files.catbox.moe/4ojtc4.jpg",
    "https://files.catbox.moe/30wg78.jpg",
    "https://files.catbox.moe/4ojtc4.jpg",
    "https://files.catbox.moe/30wg78.jpg",
    "https://files.catbox.moe/4ojtc4.jpg",
    "https://files.catbox.moe/30wg78.jpg",
]


async def send_all_photos(chat_id):
    """shivi_PIC ki saari photos ek album me bhejta hai (Telegram limit: max 10)."""
    pics = list(dict.fromkeys(shivi_PIC))[:10]  # duplicate links hata ke
    if not pics:
        return
    try:
        if len(pics) == 1:
            await app.send_photo(chat_id, pics[0])
        else:
            await app.send_media_group(
                chat_id,
                [InputMediaPhoto(url) for url in pics],
            )
    except Exception as e:
        print(f"[start] album failed ({type(e).__name__}: {e})")


try:
    from pyrogram.types import LinkPreviewOptions
except ImportError:  # purana pyrogram
    LinkPreviewOptions = None


def start_msg_kwargs(text: str, photo: str) -> dict:
    """Photo ko link-preview card ki tarah text ke andar dikhata hai
    (screenshot jaisa: bada photo + blue line wala box)."""
    if LinkPreviewOptions:
        return dict(
            text=text,
            link_preview_options=LinkPreviewOptions(
                url=photo,
                prefer_large_media=True,
                show_above_text=True,
            ),
        )
    # fallback: invisible link se preview
    return dict(
        text=f"<a href='{photo}'>\u200b</a>" + text,
        disable_web_page_preview=False,
    )


async def edit_start_msg(cq, text: str, markup, photo: str = None):
    """Start message text ho ya photo, dono me edit chal jaye."""
    if cq.message.photo:
        return await cq.edit_message_caption(caption=text, reply_markup=markup)
    kwargs = start_msg_kwargs(text, photo or random.choice(shivi_PIC))
    try:
        await cq.edit_message_text(reply_markup=markup, **kwargs)
    except TypeError:
        await cq.edit_message_text(text=text, reply_markup=markup)


def _help_markup(_):
    """Help panel keyboard (help_pannel pehle se InlineKeyboardMarkup return karta hai)."""
    try:
        return help_pannel(_, True)
    except TypeError:
        return help_pannel(_)


async def _send_help_photo(chat_id, _):
    """Help photo + panel bhejta hai. Fail ho to error print karke text bhejta hai."""
    caption = _["help_1"].format(config.SUPPORT_CHAT)
    try:
        return await app.send_photo(
            chat_id=chat_id,
            photo=random.choice(shivi_PIC),
            caption=caption,
            reply_markup=_help_markup(_),
        )
    except Exception as e:
        print(f"[help] failed ({type(e).__name__}: {e})")
        traceback.print_exc()
        return await app.send_message(chat_id, caption)


# ======================================================
# 📖 HELP (photo ke saath)
# group=-1 => ye handlers help plugin se pehle chalte hain
# ======================================================

@app.on_message(
    filters.command(["help"]) & filters.private & ~BANNED_USERS,
    group=-1,
)
@LanguageStart
async def help_pm(client, message: Message, _):
    try:
        await message.delete()
    except Exception:
        pass

    await _send_help_photo(message.chat.id, _)
    message.stop_propagation()


@app.on_callback_query(
    filters.regex("^settings_back_helper$") & ~BANNED_USERS,
    group=-1,
)
async def help_open_cb(client, CallbackQuery):
    try:
        await CallbackQuery.answer()
    except Exception:
        pass

    _ = get_string(await get_lang(CallbackQuery.message.chat.id))

    # text message ko photo me edit nahi kar sakte, isliye delete + photo send
    try:
        await CallbackQuery.message.delete()
    except Exception:
        pass

    await _send_help_photo(CallbackQuery.message.chat.id, _)
    CallbackQuery.stop_propagation()


@app.on_message(filters.command(["start"]) & filters.private & ~BANNED_USERS)
@LanguageStart
async def start_pm(client, message: Message, _):
    await add_served_user(message.from_user.id)

    try:
        await message.delete()
    except:
        pass

    if len(message.text.split()) > 1:
        name = message.text.split(None, 1)[1]

        if name[0:4] == "help":
            keyboard = help_pannel(_)

            return await message.reply_photo(
                random.choice(shivi_PIC),
                caption=_["help_1"].format(config.SUPPORT_CHAT),
                reply_markup=keyboard,
            )

        if name[0:3] == "sud":
            await sudoers_list(
                client=client,
                message=message,
                _=_,
            )

            if await is_on_off(2):
                return await app.send_message(
                    chat_id=config.LOGGER_ID,
                    text=(
                        f"✦ {message.from_user.mention} "
                        f"ᴊᴜsᴛ sᴛᴧʀᴛєᴅ ᴛʜє ʙᴏᴛ ᴛᴏ ᴄʜєᴄᴋ "
                        f"<b>𝐒꯭ᴜ꯭ᴅ꯭ᴏ꯭ʟ꯭ɪ꯭s꯭ᴛ</b>.\n\n"

                        f"<b>✦ 𝐔꯭s꯭є꯭ʀ ꯭༭꯭ 𝐈꯭𝐃 ➠</b> "
                        f"<code>{message.from_user.id}</code>\n"

                        f"<b>✦ 𝐔꯭s꯭є꯭ʀ꯭η꯭ᴧ꯭ϻ꯭є ➠</b> "
                        f"@{message.from_user.username}"
                    ),
                )

            return

        if name[0:3] == "inf":
            m = await message.reply_text("🔎")

            query = (str(name)).replace("info_", "", 1)
            query = f"https://www.youtube.com/watch?v={query}"

            results = VideosSearch(query, limit=1)

            for result in (await results.next())["result"]:
                title = result["title"]
                duration = result["duration"]
                views = result["viewCount"]["short"]
                thumbnail = result["thumbnails"][0]["url"].split("?")[0]
                channellink = result["channel"]["link"]
                channel = result["channel"]["name"]
                link = result["link"]
                published = result["publishedTime"]

            searched_text = _["start_6"].format(
                title,
                duration,
                views,
                published,
                channellink,
                channel,
                app.mention,
            )

            key = InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            text=_["S_B_8"],
                            url=link,
                            style=enums.ButtonStyle.PRIMARY,
                        ),
                        InlineKeyboardButton(
                            text=_["S_B_9"],
                            url=config.SUPPORT_CHAT,
                            style=enums.ButtonStyle.SUCCESS,
                        ),
                    ],
                ]
            )

            await m.delete()

            await app.send_photo(
                chat_id=message.chat.id,
                photo=thumbnail,
                caption=searched_text,
                reply_markup=key,
            )

            if await is_on_off(2):
                return await app.send_message(
                    chat_id=config.LOGGER_ID,
                    text=(
                        f"✦ {message.from_user.mention} "
                        f"ᴊᴜsᴛ sᴛᴧʀᴛєᴅ ᴛʜє ʙᴏᴛ ᴛᴏ ᴄʜєᴄᴋ "
                        f"<b>𝐓꯭ʀ꯭ᴧ꯭ᴄ꯭ᴋ ꯭༭꯭ 𝐈꯭η꯭ғ꯭ᴏ꯭ʀ꯭ϻ꯭ᴧ꯭ᴛ꯭ɪ꯭ᴏ꯭η</b>.\n\n"

                        f"✦ <b>𝐔꯭s꯭є꯭ʀ ꯭༭꯭ 𝐈꯭𝐃 ➠</b> "
                        f"<code>{message.from_user.id}</code>\n"

                        f"✦ <b>𝐔꯭s꯭є꯭ʀ꯭η꯭ᴧ꯭ϻ꯭є ➠</b> "
                        f"@{message.from_user.username}"
                    ),
                )

    else:
        await send_all_photos(message.chat.id)

        out = private_panel(_)

        msg_args = start_msg_kwargs(
            _["start_2"].format(
                message.from_user.mention,
                app.mention,
            ),
            random.choice(shivi_PIC),
        )
        msg_args["reply_markup"] = InlineKeyboardMarkup(out)
        await message.reply_text(**msg_args)

        if await is_on_off(2):
            return await app.send_message(
                chat_id=config.LOGGER_ID,
                text=(
                    f"{message.from_user.mention} "
                    f"ᴊᴜsᴛ sᴛᴧʀᴛєᴅ ᴛʜє ʙᴏᴛ.\n\n"

                    f"<b>ᴜsєʀ ɪᴅ :</b> "
                    f"<code>{message.from_user.id}</code>\n"

                    f"<b>ᴜsєʀηᴧϻє :</b> "
                    f"@{message.from_user.username}"
                ),
            )


# ======================================================
# 🆘 SUPPORT INFO  (Support button → info + Support/Updates + Back)
# ======================================================

SUPPORT_INFO_TEXT = (
    "✨ <b><a href='{chat}'>{bot}</a> sᴜᴘᴘᴏʀᴛ ɪηғᴏʀϻᴧᴛɪᴏη</b>\n\n"
    "❏ ɪғ ʏᴏᴜ ʜᴧᴠє ᴧηʏ ɪssᴜєs, ʙᴜɢs ᴏʀ ηєєᴅ ʜєʟᴘ ᴜsɪηɢ ᴛʜє ʙᴏᴛ, "
    "ᴊᴏɪη ᴏᴜʀ sᴜᴘᴘᴏʀᴛ ᴄʜᴧᴛ.\n\n"
    "📢 ᴊᴏɪη ᴏᴜʀ ᴏғғɪᴄɪᴧʟ ᴄʜᴧηηєʟ ᴛᴏ ɢєᴛ ʟᴧᴛєsᴛ ᴜᴘᴅᴧᴛєs ᴧηᴅ ηєᴡs.\n\n"
    "❖ ᴄʟɪᴄᴋ ᴛʜє ʙᴜᴛᴛᴏηs ʙєʟᴏᴡ ᴛᴏ ᴊᴏɪη sᴜᴘᴘᴏʀᴛ ᴄʜᴧᴛ ᴧηᴅ ᴄʜᴧηηєʟ"
)


@app.on_callback_query(filters.regex("^support_info$") & ~BANNED_USERS)
async def support_info_cb(client, CallbackQuery):
    try:
        await CallbackQuery.answer()
    except Exception:
        pass

    _ = get_string(await get_lang(CallbackQuery.message.chat.id))

    await edit_start_msg(
        CallbackQuery,
        SUPPORT_INFO_TEXT.format(chat=config.SUPPORT_CHAT, bot=app.mention),
        InlineKeyboardMarkup(support_info_panel(_)),
    )


@app.on_callback_query(filters.regex("^back_to_start$") & ~BANNED_USERS)
async def back_to_start_cb(client, CallbackQuery):
    try:
        await CallbackQuery.answer()
    except Exception:
        pass

    _ = get_string(await get_lang(CallbackQuery.message.chat.id))

    await edit_start_msg(
        CallbackQuery,
        _["start_2"].format(CallbackQuery.from_user.mention, app.mention),
        InlineKeyboardMarkup(private_panel(_)),
    )


# ======================================================
# 📩 JOIN REQUEST → PRIVATE WELCOME
# ======================================================

@app.on_chat_join_request()
async def join_request_welcome(
    client,
    request: ChatJoinRequest,
):
    user = request.from_user

    if not user:
        return

    try:
        language = await get_lang(request.chat.id)
        _ = get_string(language)

        user_chat_id = (
            getattr(request, "user_chat_id", None)
            or user.id
        )

        group_title = request.chat.title or "ᴛʜɪs ɢʀᴏᴜᴘ"

        caption = (
    f"<b>❏ ˹ᴡєʟᴄᴏϻє, {user.mention} 🇮🇳˼</b>\n\n"
    f"˹ʏᴏᴜʀ ʀєǫᴜєsᴛ ᴛᴏ ᴊᴏɪη "
    f"<b>{group_title}</b> ʜᴧs ʙєєη ʀєᴄєɪᴠєᴅ˼ ✅\n\n"
    f"˹єηᴊσʏ ᴜηʟɪϻɪᴛєᴅ ϻᴜsɪᴄ ᴧηᴅ ᴠɪʙєs˼ 🎧\n\n"
    f"❏ ʜɪɢʜ ǫᴜᴧʟɪᴛʏ ϻᴜsɪᴄ 🎶\n"
    f"❏ ғᴧsᴛ & sϻᴏᴏᴛʜ ᴘʟᴧʏʙᴧᴄᴋ ♡\n"
    f"❏ sᴛᴧʙʟє ϻᴜsɪᴄ єxᴘєʀɪєηᴄє ✨\n\n"
    f"˹ᴜsє /start ᴛᴏ ʙєɢɪη˼"
        )

        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        text=_["S_B_14"],
                        callback_data="abot_cb",
                        style=enums.ButtonStyle.PRIMARY,
                    )
                ],
                [
                    InlineKeyboardButton(
                        text=_["S_B_6"],
                        url=config.SUPPORT_CHANNEL,
                        style=enums.ButtonStyle.SUCCESS,
                    ),
                    InlineKeyboardButton(
                        text=_["S_B_9"],
                        url=config.SUPPORT_CHAT,
                        style=enums.ButtonStyle.SUCCESS,
                    ),
                ],
            ]
        )

        await app.send_photo(
            chat_id=user_chat_id,
            photo=random.choice(shivi_PIC),
            has_spoiler=True,
            caption=caption,
            reply_markup=keyboard,
        )

    except Exception as ex:
        print(f"[JOIN REQUEST] {ex}")


@app.on_message(
    filters.command(["start"])
    & filters.group
    & ~BANNED_USERS
)
@LanguageStart
async def start_gp(client, message: Message, _):
    out = start_panel(_)

    uptime = int(time.time() - _boot_)

    await send_all_photos(message.chat.id)

    await message.reply_photo(
        random.choice(shivi_PIC),
        has_spoiler=True,
        caption=_["start_1"].format(
            app.mention,
            get_readable_time(uptime),
        ),
        reply_markup=InlineKeyboardMarkup(out),
    )

    return await add_served_chat(message.chat.id)


@app.on_message(filters.new_chat_members, group=-1)
async def welcome(client, message: Message):
    for member in message.new_chat_members:
        try:
            language = await get_lang(message.chat.id)
            _ = get_string(language)

            if await is_banned_user(member.id):
                try:
                    await message.chat.ban_member(member.id)
                except:
                    pass

            if member.id == app.id:

                if message.chat.type != ChatType.SUPERGROUP:
                    await message.reply_text(_["start_4"])
                    return await app.leave_chat(
                        message.chat.id
                    )

                if message.chat.id in await blacklisted_chats():
                    await message.reply_text(
                        _["start_5"].format(
                            app.mention,
                            f"https://t.me/{app.username}?start=sudolist",
                            config.SUPPORT_CHAT,
                        ),
                        disable_web_page_preview=True,
                    )

                    return await app.leave_chat(
                        message.chat.id
                    )

                out = start_panel(_)

                await message.reply_text(
                    text=_["start_3"].format(
                        message.from_user.mention,
                        app.mention,
                        message.chat.title,
                        app.mention,
                    ),
                    reply_markup=InlineKeyboardMarkup(out),
                )

                await add_served_chat(
                    message.chat.id
                )

                await message.stop_propagation()

        except Exception as ex:
            print(ex)


# ======================================================
# ©️ 2025-26 All Rights Reserved by Purvi Bots (Im-Notcoder) 😎
#
# 🧑‍💻 Developer : t.me/TheSigmaCoder
# 🔗 Source link : GitHub.com/Im-Notcoder/Purvi-V3
# 📢 Telegram channel : t.me/Purvi_Bots
# ======================================================
