# ===========================================================
# ©️ 2025-26 All Rights Reserved by Purvi Bots (Im-Notcoder) 🚀
#
# This source code is under MIT License 📜
# ❌ Unauthorized forking, importing, or using this code
#    without giving proper credit will result in legal action ⚠️
#
# 📩 DM for permission : @TheSigmaCoder
# ===========================================================

import asyncio
from typing import Union

from ShiviMusic.misc import db
from ShiviMusic.utils.autoplay import remember_played
from ShiviMusic.utils.formatters import check_duration, seconds_to_min
from config import autoclean, time_to_seconds


def _add_to_db(chat_id, put, forceplay):
    queue = db.setdefault(chat_id, [])
    if forceplay:
        queue.insert(0, put)
    else:
        queue.append(put)


async def put_queue(
    chat_id,
    original_chat_id,
    file,
    title,
    duration,
    user,
    vidid,
    user_id,
    stream,
    forceplay: Union[bool, str] = None,
):
    title = (title or "").title()
    try:
        if vidid and isinstance(vidid, str) and len(vidid) == 11:
            remember_played(chat_id, vidid, title)
    except Exception:
        pass
    try:
        duration_in_seconds = max(time_to_seconds(duration) - 3, 0)
    except Exception:
        duration_in_seconds = 0
    put = {
        "title": title,
        "dur": duration,
        "streamtype": stream,
        "by": user,
        "user_id": user_id,
        "chat_id": original_chat_id,
        "file": file,
        "vidid": vidid,
        "seconds": duration_in_seconds,
        "played": 0,
    }
    _add_to_db(chat_id, put, forceplay)
    autoclean.append(file)


async def put_queue_index(
    chat_id,
    original_chat_id,
    file,
    title,
    duration,
    user,
    vidid,
    stream,
    forceplay: Union[bool, str] = None,
):
    dur = 0
    if vidid and "20.212.146.162" in str(vidid):
        try:
            dur = await asyncio.get_event_loop().run_in_executor(
                None, check_duration, vidid
            )
            duration = seconds_to_min(dur)
        except Exception:
            duration = "ᴜʀʟ sᴛʀᴇᴀᴍ"
            dur = 0
    put = {
        "title": title,
        "dur": duration,
        "streamtype": stream,
        "by": user,
        "chat_id": original_chat_id,
        "file": file,
        "vidid": vidid,
        "seconds": dur,
        "played": 0,
    }
    _add_to_db(chat_id, put, forceplay)

# ===========================================================
# ©️ 2025-26 All Rights Reserved by Purvi Bots (Im-Notcoder) 😎
#
# 🧑‍💻 Developer : t.me/TheSigmaCoder
# 🔗 Source link : GitHub.com/Im-Notcoder/Shivi-V2
# 📢 Telegram channel : t.me/Purvi_Bots
# ===========================================================
