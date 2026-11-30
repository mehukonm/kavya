# ===========================================================
# 🖼 NOW PLAYING THUMBNAIL — yellow "NOW PLAYING" style (Duvidha wala)
#
# Left : yellow NOW PLAYING pill, title (Honey Salt font), channel,
#        views | duration, progress bar, "Player : @bot"
# Right: song cover inside a glowing yellow rounded frame
# Bottom-right: credit text (BY_TEXT)
#
# Use:
#   from ShiviMusic.utils.thumbnails import get_thumb
#   thumb = await get_thumb(videoid)
# ===========================================================

import asyncio
import glob
import io
import os
import random
import traceback

import aiohttp
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1280, 720
BLUR_RADIUS = 40
YELLOW = (255, 238, 0, 255)
BY_TEXT = "By : @kirti_bots"  # niche right me dikhne wala credit (yahin se badlo)

_ASSETS = os.path.join(os.path.dirname(__file__), "..", "assets")


def _a(name):
    return os.path.join(_ASSETS, name)


# Title -> Honey Salt (assets/f.ttf), baaki sab Poppins
_TITLE_FONTS = [_a("f.ttf"), _a("f (1).ttf"), _a("font.ttf")]
_BOLD_FONTS = [_a("Poppins-Bold.ttf"), _a("font.ttf")]
_SEMI_FONTS = [_a("font.ttf"), _a("Poppins-Medium.ttf"), _a("Poppins-Bold.ttf")]
_FALLBACK = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def _load(cands, size):
    for p in list(cands) + _FALLBACK:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    try:
        return ImageFont.load_default(size)
    except Exception:
        return ImageFont.load_default()


def _cover_crop(img: Image.Image, w: int, h: int) -> Image.Image:
    iw, ih = img.size
    sc = max(w / iw, h / ih)
    img = img.resize((int(iw * sc) + 1, int(ih * sc) + 1), Image.LANCZOS)
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))


def _blurred_background(cover: Image.Image) -> Image.Image:
    bg = _cover_crop(cover, W, H).filter(ImageFilter.GaussianBlur(BLUR_RADIUS))
    dark = Image.new("RGB", (W, H), (0, 0, 0))
    return Image.blend(bg, dark, 0.5)


def _rounded(img: Image.Image, radius: int) -> Image.Image:
    img = img.convert("RGBA")
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *img.size), radius, fill=255)
    img.putalpha(mask)
    return img


def _wrap_title(draw, text: str, font, max_w: int, max_lines: int = 2):
    """Title ko max 2 line me todta hai; zyada ho to aakhri line ke end me ' ...'."""
    words = str(text or "").split()
    lines, cur = [], ""
    i = 0
    while i < len(words):
        w = words[i]
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w:
            cur = trial
            i += 1
            continue
        if cur:
            lines.append(cur)
            cur = ""
            if len(lines) == max_lines:
                break
            continue
        # ek hi lamba word -> characters se kaato
        piece = w
        while piece and draw.textlength(piece, font=font) > max_w:
            piece = piece[:-1]
        lines.append(piece)
        cur = ""
        words[i] = w[len(piece):] or ""
        if not words[i]:
            i += 1
        if len(lines) == max_lines:
            break
    if cur and len(lines) < max_lines:
        lines.append(cur)
        i = len(words)
    if i < len(words) or (len(lines) == max_lines and "".join(lines) != "".join(words)):
        last = lines[-1] if lines else ""
        while last and draw.textlength(last + " ...", font=font) > max_w:
            last = last[:-1]
        lines[-1] = last.rstrip() + " ..."
    return lines or [""]


def _fit_text(draw, text: str, font, max_w: int) -> str:
    text = str(text or "")
    if draw.textlength(text, font=font) <= max_w:
        return text
    while text and draw.textlength(text + "...", font=font) > max_w:
        text = text[:-1]
    return text.rstrip() + "..."


def _to_seconds(dur: str):
    try:
        parts = [int(x) for x in str(dur).strip().split(":")]
    except Exception:
        return None
    sec = 0
    for p in parts:
        sec = sec * 60 + p
    return sec or None


def _fmt(sec: int) -> str:
    h, rem = divmod(int(sec), 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _bot_username() -> str:
    try:
        from ShiviMusic import app

        if app.username:
            return "@" + app.username
    except Exception:
        pass
    return "@MusicBot"


def compose_thumb(cover: Image.Image, title: str, artist: str, duration: str,
                  views: str, path: str):
    cover = cover.convert("RGB")
    canvas = _blurred_background(cover).convert("RGBA")
    white = (255, 255, 255, 255)

    # ================= RIGHT: cover in glowing yellow frame =================
    fx0, fy0, fx1, fy1 = 641, 107, 1229, 594  # outer frame
    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).rounded_rectangle(
        (fx0, fy0, fx1, fy1), 40, outline=YELLOW[:3] + (255,), width=12
    )
    canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((fx0, fy0, fx1, fy1), 40, outline=YELLOW, width=12)
    ix0, iy0, ix1, iy1 = 660, 125, 1210, 575
    canvas.alpha_composite(
        _rounded(_cover_crop(cover, ix1 - ix0, iy1 - iy0), 26), (ix0, iy0)
    )

    # ================= LEFT =================
    X = 80
    # NOW PLAYING pill
    f_pill = _load(_BOLD_FONTS, 27)
    d.rounded_rectangle((X, 116, 327, 154), 19, fill=YELLOW)
    d.text(((X + 327) // 2, 135), "NOW PLAYING", font=f_pill, fill=(20, 20, 20, 255), anchor="mm")

    # title (max 2 lines)
    f_title = _load(_TITLE_FONTS, 64)
    lines = _wrap_title(d, title or "Unknown Title", f_title, 500)
    cy = 252
    step = 75
    ys = [cy] if len(lines) == 1 else [cy - step // 2, cy + step // 2]

    # soft shadow behind all left text
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    for ln, y in zip(lines, ys):
        sd.text((X, y + 4), ln, font=f_title, fill=(0, 0, 0, 170), anchor="lm")

    f_artist = _load(_SEMI_FONTS, 40)
    f_meta = _load(_SEMI_FONTS, 29)
    f_time = _load(_SEMI_FONTS, 21)
    f_player = _load(_SEMI_FONTS, 28)
    artist_txt = _fit_text(d, artist or "Unknown", f_artist, 480)
    dur = duration or "0:00"
    dur_txt = f"{dur} Minutes" if _to_seconds(dur) else str(dur)
    meta_txt = f"{views} Views  |  {dur_txt}" if views else dur_txt
    player_txt = f"Player :  {_bot_username()}"
    sd.text((X, 395), artist_txt, font=f_artist, fill=(0, 0, 0, 150), anchor="lm")
    sd.text((X, 434), meta_txt, font=f_meta, fill=(0, 0, 0, 150), anchor="lm")
    sd.text((X, 576), player_txt, font=f_player, fill=(0, 0, 0, 150), anchor="lm")
    canvas.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    d = ImageDraw.Draw(canvas)

    for ln, y in zip(lines, ys):
        d.text((X, y), ln, font=f_title, fill=white, anchor="lm")

    # yellow underline
    d.rounded_rectangle((X, 337, X + 101, 341), 2, fill=YELLOW)

    d.text((X, 393), artist_txt, font=f_artist, fill=(238, 238, 238, 255), anchor="lm")
    d.text((X, 432), meta_txt, font=f_meta, fill=(214, 214, 220, 255), anchor="lm")

    # progress bar (decorative, ~1/3 played like the reference)
    bx0, bx1, by = X, 510, 491
    frac = 0.34
    total = _to_seconds(dur)
    elapsed = _fmt(total * frac) if total else "0:00"
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    o = ImageDraw.Draw(ov)
    o.rounded_rectangle((bx0, by - 4, bx1, by + 4), 4, fill=(255, 255, 255, 95))
    kx = bx0 + int((bx1 - bx0) * frac)
    o.rounded_rectangle((bx0, by - 4, kx, by + 4), 4, fill=YELLOW)
    o.ellipse((kx - 13, by - 13, kx + 13, by + 13), fill=white)
    canvas.alpha_composite(ov)
    d = ImageDraw.Draw(canvas)

    d.text((bx0, 524), elapsed, font=f_time, fill=white, anchor="lm")
    d.text((bx1, 524), dur, font=f_time, fill=white, anchor="rm")
    d.text((X, 574), player_txt, font=f_player, fill=(214, 214, 220, 255), anchor="lm")

    # bottom-right credit
    f_by = _load(_BOLD_FONTS, 24)
    d.text((W - 25, 687), BY_TEXT, font=f_by, fill=YELLOW, anchor="rm")

    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    canvas.convert("RGB").save(path, "JPEG", quality=92)
    return path


async def _download(session, vidid: str):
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


def _views_text(r) -> str:
    """Search result se '16K' jaisa short view count (na mile to '')."""
    vc = r.get("viewCount") or {}
    raw = vc.get("text") if isinstance(vc, dict) else str(vc)
    digits = "".join(ch for ch in str(raw or "") if ch.isdigit())
    if not digits:
        return ""
    n = int(digits)
    if n >= 1_000_000_000:
        return f"{n / 1_000_000_000:.1f}B".replace(".0B", "B")
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".replace(".0M", "M")
    if n >= 1_000:
        return f"{n // 1_000}K"
    return str(n)


async def _meta(session, videoid: str):
    """(title, artist, duration, views) -- jo library mile usse; sab fail ho to oEmbed."""
    url = f"https://www.youtube.com/watch?v={videoid}"
    # 1) py_yt
    try:
        from py_yt import VideosSearch

        r = (await VideosSearch(url, limit=1).next())["result"][0]
        return r.get("title"), (r.get("channel") or {}).get("name"), r.get("duration"), _views_text(r)
    except Exception:
        pass
    # 2) youtubesearchpython (async)
    try:
        from youtubesearchpython.__future__ import VideosSearch

        r = (await VideosSearch(url, limit=1).next())["result"][0]
        return r.get("title"), (r.get("channel") or {}).get("name"), r.get("duration"), _views_text(r)
    except Exception:
        pass
    # 3) youtubesearchpython (sync)
    try:
        from youtubesearchpython import VideosSearch

        res = await asyncio.get_running_loop().run_in_executor(
            None, lambda: VideosSearch(url, limit=1).result()
        )
        r = res["result"][0]
        return r.get("title"), (r.get("channel") or {}).get("name"), r.get("duration"), _views_text(r)
    except Exception:
        pass
    # 4) YouTube oEmbed (kisi library ki zarurat nahi)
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


async def get_thumb(videoid, *args, title=None, artist=None, duration=None, views=None, **kwargs):
    """Blur-background now-playing thumbnail banata hai. Fail => YouTube thumb URL.

    Purane code ke saare call styles chalte hain: get_thumb(vidid),
    get_thumb(vidid, user_id), get_thumb(vidid, a, b, c ...) -- extra args ignore.
    """
    videoid = str(videoid)
    title = title if isinstance(title, str) else None
    artist = artist if isinstance(artist, str) else None
    duration = duration if isinstance(duration, str) else None
    views = views if isinstance(views, str) else None
    fallback = f"https://i.ytimg.com/vi/{videoid}/hqdefault.jpg"

    # har baar naya color chahiye isliye cache reuse nahi karte; purani files hata do
    os.makedirs("cache", exist_ok=True)
    for old in glob.glob(f"cache/{videoid}_np_*.jpg"):
        try:
            os.remove(old)
        except Exception:
            pass
    path = f"cache/{videoid}_np_{random.randint(1000, 9999)}.jpg"
    try:
        async with aiohttp.ClientSession() as session:
            if not (title and artist and duration):
                t, a, dur, v = await _meta(session, videoid)
                title, artist, duration, views = title or t, artist or a, duration or dur, views or v
            cover = await _download(session, videoid)
        if cover is None:
            print(f"[THUMB] cover download fail for {videoid}")
            return fallback
        await asyncio.get_running_loop().run_in_executor(
            None,
            compose_thumb,
            cover,
            title or "Unknown Title",
            artist or "YouTube",
            duration or "0:00",
            views or "",
            path,
        )
        return path
    except Exception:
        print("[THUMB] FAIL -> fallback image. Error:")
        traceback.print_exc()
        return fallback


gen_thumb = get_thumb  # purane naam se bhi chale
