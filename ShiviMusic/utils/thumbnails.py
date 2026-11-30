# ===========================================================
# 🖼 NOW PLAYING THUMBNAIL — random colour theme card
#    (har baar accent + background colour badalta hai, font same)
#
# Design: blurred dark background, left me "NOW PLAYING" orange pill,
# 2-line title, channel, views | duration, orange progress bar,
# "Player : @bot"; right me orange glow frame ke andar song image;
# neeche right me yellow credit text.
#
# Use (purane jaisa hi):
#   from ShiviMusic.utils.thumbnails import get_thumb
#   thumb = await get_thumb(videoid)
#
# 🔤 FONT: title ke liye apni font file yaha rakho ->
#   ShiviMusic/assets/title_font.ttf
# ===========================================================

import asyncio
import glob
import io
import os
import random
import traceback

import aiohttp
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W, H = 1280, 720
ORANGE = (255, 138, 0)

# 🎨 Har baar random theme: (accent colour, background tint)
THEMES = [
    ((255, 138, 0),   (60, 30, 5)),     # orange
    ((255, 45, 85),   (60, 8, 25)),     # pink-red
    ((0, 200, 255),   (5, 35, 60)),     # cyan
    ((140, 82, 255),  (30, 15, 60)),    # purple
    ((0, 230, 118),   (5, 50, 25)),     # green
    ((255, 214, 0),   (55, 45, 5)),     # yellow
    ((255, 64, 129),  (55, 10, 40)),    # magenta
    ((41, 121, 255),  (8, 22, 65)),     # blue
    ((255, 87, 34),   (60, 18, 8)),     # deep orange
    ((29, 233, 182),  (5, 48, 45)),     # teal
    ((224, 64, 251),  (45, 10, 55)),    # violet
    ((255, 255, 255), (25, 25, 30)),    # white / dark
]
TINT_STRENGTH = 0.45   # background par colour kitna chadhe (0-1)
_last_theme = [None]


def _pick_theme():
    choices = [t for t in THEMES if t != _last_theme[0]] or THEMES
    t = random.choice(choices)
    _last_theme[0] = t
    return t


def _text_on(color):
    """Accent ke upar dark ya light text — jo padhne me saaf ho."""
    r, g, b = color[:3]
    return (25, 15, 0) if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else (255, 255, 255)
BOT_USERNAME = "@kirtiprobot"   # "Player : ..." line (bot ka username)
CREDIT_TEXT = "By : @kirtibots"    # neeche right wala yellow text
BLUR_RADIUS = 35

_ASSETS = os.path.join(os.path.dirname(__file__), "..", "assets")


def _a(name):
    return os.path.join(_ASSETS, name)


_TITLE_FONTS = [
    _a("title_font.ttf"), _a("font.ttf"), _a("font2.ttf"), _a("font3.ttf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
_UI_FONTS = [
    _a("font2.ttf"), _a("font.ttf"), _a("font3.ttf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def _load(cands, size):
    for p in cands:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    try:
        return ImageFont.load_default(size)
    except Exception:
        return ImageFont.load_default()


def _bot_username():
    try:
        from ShiviMusic import app  # type: ignore

        u = getattr(app, "username", None)
        if u:
            return "@" + str(u).lstrip("@")
    except Exception:
        pass
    return BOT_USERNAME


def _cover_crop(img, w, h):
    iw, ih = img.size
    sc = max(w / iw, h / ih)
    img = img.resize((int(iw * sc) + 1, int(ih * sc) + 1), Image.LANCZOS)
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))


def _rounded(img, radius):
    img = img.convert("RGBA")
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *img.size), radius, fill=255)
    img.putalpha(mask)
    return img


def _trim(draw, text, font, max_w):
    text = str(text or "")
    if draw.textlength(text, font=font) <= max_w:
        return text
    while text and draw.textlength(text + "...", font=font) > max_w:
        text = text[:-1]
    return text.rstrip() + "..."


def _two_lines(draw, text, font, max_w):
    words = str(text or "").split()
    if not words:
        return "", ""
    line1, i = "", 0
    while i < len(words):
        test = (line1 + " " + words[i]).strip()
        if draw.textlength(test, font=font) <= max_w:
            line1 = test
            i += 1
        else:
            break
    if i >= len(words):
        return line1, ""
    if not line1:  # ek hi bada word
        line1, i = _trim(draw, words[0], font, max_w), 1
    return line1, _trim(draw, " ".join(words[i:]), font, max_w)


def _secs(duration):
    try:
        sec = 0
        for p in str(duration).split(":"):
            sec = sec * 60 + int(p)
        return sec
    except Exception:
        return 0


def _fmt(sec):
    return f"{int(sec) // 60}:{int(sec) % 60:02d}"


def compose_thumb(cover, title, artist, views, duration, path, theme=None):
    ACCENT, TINT = theme or _pick_theme()
    cover = cover.convert("RGB")
    bg = _cover_crop(cover, W, H).filter(ImageFilter.GaussianBlur(BLUR_RADIUS))
    bg = ImageEnhance.Brightness(bg).enhance(0.40)
    bg = Image.blend(bg, Image.new("RGB", (W, H), TINT), TINT_STRENGTH)
    canvas = bg.convert("RGBA")

    # ---- right: orange glow frame + song image ----
    fx1, fy1, fx2, fy2 = 641, 107, 1229, 594
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        (fx1, fy1, fx2, fy2), 34, outline=ACCENT + (255,), width=12
    )
    canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((fx1, fy1, fx2, fy2), 34, outline=ACCENT, width=8)
    ix1, iy1, ix2, iy2 = 660, 125, 1210, 575
    art = _rounded(_cover_crop(cover, ix2 - ix1, iy2 - iy1), 22)
    canvas.alpha_composite(art, (ix1, iy1))
    d = ImageDraw.Draw(canvas)

    # ---- NOW PLAYING pill ----
    d.rounded_rectangle((80, 116, 327, 154), 19, fill=ACCENT)
    d.text((203, 135), "NOW PLAYING", font=_load(_UI_FONTS, 26),
           fill=_text_on(ACCENT), anchor="mm")

    # ---- title (2 lines) ----
    f_title = _load(_TITLE_FONTS, 58)
    l1, l2 = _two_lines(d, title, f_title, 500)
    d.text((80, 180), l1, font=f_title, fill="white")
    if l2:
        d.text((80, 250), l2, font=f_title, fill="white")

    # ---- orange small line ----
    d.rectangle((80, 336, 181, 341), fill=ACCENT)

    # ---- channel + views | duration ----
    f_ch = _load(_UI_FONTS, 38)
    f_sm = _load(_UI_FONTS, 28)
    d.text((80, 372), _trim(d, artist or "Unknown", f_ch, 500), font=f_ch,
           fill=(235, 235, 235))
    info = " | ".join([x for x in (views, f"{duration} Minutes") if x])
    d.text((80, 416), info, font=f_sm, fill=(215, 215, 215))

    # ---- progress bar ----
    total = max(_secs(duration), 1)
    pos = int(total * random.uniform(0.2, 0.5))
    bx1, bx2, by = 80, 510, 490
    cx = bx1 + int((bx2 - bx1) * pos / total)
    d.rounded_rectangle((bx1, by - 3, bx2, by + 3), 3, fill=(95, 95, 110))
    d.rounded_rectangle((bx1, by - 3, cx, by + 3), 3, fill=ACCENT)
    d.ellipse((cx - 13, by - 13, cx + 13, by + 13), fill="white")
    f_t = _load(_UI_FONTS, 20)
    d.text((bx1, 515), _fmt(pos), font=f_t, fill=(225, 225, 225))
    d.text((bx2, 515), duration, font=f_t, fill=(225, 225, 225), anchor="ra")

    # ---- player + credit ----
    d.text((80, 560), f"Player :  {_bot_username()}", font=_load(_UI_FONTS, 28),
           fill=(205, 205, 205))
    d.text((W - 25, H - 28), CREDIT_TEXT, font=_load(_UI_FONTS, 26),
           fill=(255, 235, 0), anchor="rs")

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    canvas.convert("RGB").save(path, "JPEG", quality=92)
    return path


async def _download(session, vidid):
    for q in ("maxresdefault", "sddefault", "hqdefault", "mqdefault"):
        try:
            async with session.get(
                f"https://i.ytimg.com/vi/{vidid}/{q}.jpg",
                timeout=aiohttp.ClientTimeout(total=8),
            ) as r:
                if r.status == 200:
                    img = Image.open(io.BytesIO(await r.read())).convert("RGB")
                    if img.width > 200:
                        return img
        except Exception:
            continue
    return None


def _parse(r):
    views = ((r.get("viewCount") or {}).get("short")) or ""
    views = views.replace(" views", " Views").replace(" view", " View")
    return (r.get("title"), (r.get("channel") or {}).get("name"),
            r.get("duration"), views)


async def _meta(session, videoid):
    """(title, artist, duration, views) -- jo library mile usse; sab fail to oEmbed."""
    url = f"https://www.youtube.com/watch?v={videoid}"
    try:
        from py_yt import VideosSearch

        return _parse((await VideosSearch(url, limit=1).next())["result"][0])
    except Exception:
        pass
    try:
        from youtubesearchpython.__future__ import VideosSearch

        return _parse((await VideosSearch(url, limit=1).next())["result"][0])
    except Exception:
        pass
    try:
        from youtubesearchpython import VideosSearch

        res = await asyncio.get_running_loop().run_in_executor(
            None, lambda: VideosSearch(url, limit=1).result()
        )
        return _parse(res["result"][0])
    except Exception:
        pass
    try:
        async with session.get(
            "https://www.youtube.com/oembed",
            params={"url": url, "format": "json"},
            timeout=aiohttp.ClientTimeout(total=8),
        ) as r:
            if r.status == 200:
                j = await r.json()
                return j.get("title"), j.get("author_name"), None, ""
    except Exception:
        pass
    return None, None, None, ""


async def get_thumb(videoid, *args, title=None, artist=None, duration=None,
                    views=None, **kwargs):
    """NOW PLAYING card banata hai. Fail => YouTube thumb URL.

    get_thumb(vidid), get_thumb(vidid, user_id), get_thumb(vidid, a, b ...)
    -- sab chalte hain, extra args ignore.
    """
    videoid = str(videoid)
    title = title if isinstance(title, str) else None
    artist = artist if isinstance(artist, str) else None
    duration = duration if isinstance(duration, str) else None
    views = views if isinstance(views, str) else None
    fallback = f"https://i.ytimg.com/vi/{videoid}/hqdefault.jpg"

    os.makedirs("cache", exist_ok=True)
    for old in glob.glob(f"cache/{videoid}_np_*.jpg"):
        try:
            os.remove(old)
        except Exception:
            pass
    path = f"cache/{videoid}_np_{random.randint(1000, 9999)}.jpg"
    try:
        async with aiohttp.ClientSession() as session:
            if not (title and artist and duration and views is not None):
                t, a, dur, v = await _meta(session, videoid)
                title, artist = title or t, artist or a
                duration, views = duration or dur, (views if views is not None else v)
            cover = await _download(session, videoid)
        if cover is None:
            print(f"[THUMB] cover download fail for {videoid}")
            return fallback
        await asyncio.get_running_loop().run_in_executor(
            None, compose_thumb, cover, title or "Unknown Title",
            artist or "YouTube", views or "", duration or "0:00", path,
        )
        return path
    except Exception:
        print("[THUMB] FAIL -> fallback image. Error:")
        traceback.print_exc()
        return fallback


gen_thumb = get_thumb  # purane naam se bhi chale
