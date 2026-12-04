import asyncio
import logging
import os
import re
from typing import Union
import yt_dlp
from pyrogram.enums import MessageEntityType
from pyrogram.types import Message
from py_yt import VideosSearch
import aiohttp

logger = logging.getLogger(__name__)

BETA_API_URL = os.environ.get("BETA_API_URL", "https://betaapi.tech").rstrip("/")
BETA_API_KEY = os.environ.get("BETA_API_KEY", "betaapi_public_demo_guest_key_2026")

API_URL = BETA_API_URL
API_KEY = BETA_API_KEY

DOWNLOAD_DIR = "downloads"


def _log_beta(msg: str):
    line = f"[Beta API Hub] {msg}"
    print(line, flush=True)
    logger.info(line)


def _extract_video_id(link: str) -> str:
    if not link:
        return ""
    if "v=" in link:
        return link.split("v=")[-1].split("&")[0].strip()
    if "youtu.be/" in link:
        return link.split("youtu.be/")[-1].split("?")[0].split("&")[0].strip()
    return link.strip()


def time_to_seconds(time):
    stringt = str(time)
    return sum(int(x) * 60 ** i for i, x in enumerate(reversed(stringt.split(":"))))


async def _download_from_beta_api(link: str, media_type: str, ext: str, timeout_sec: int) -> Union[str, None]:
    video_id = _extract_video_id(link)
    if not video_id or len(video_id) < 3:
        _log_beta(f"Invalid video_id from '{link}' ({media_type})")
        return None

    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    file_path = os.path.join(DOWNLOAD_DIR, f"{video_id}.{ext}")
    if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
        _log_beta(f"Using cached {media_type} ({video_id}) -> {file_path}")
        return file_path

    endpoint = "/v1/media/audio" if media_type == "audio" else "/v1/media/video"
    request_url = f"{BETA_API_URL}{endpoint}"
    params = (
        {"id": video_id, "format": "mp3", "bitrate": "320", "api_key": BETA_API_KEY}
        if media_type == "audio"
        else {"id": video_id, "quality": "720p", "api_key": BETA_API_KEY}
    )
    headers = {"X-API-Key": BETA_API_KEY}

    _log_beta(f"Downloading {media_type.upper()} for id={video_id} from {request_url}")

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                request_url,
                params=params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=timeout_sec),
            ) as resp:
                _log_beta(f"HTTP {resp.status} received from Beta API Hub for {video_id} ({media_type})")
                if resp.status != 200:
                    err_text = await resp.text()
                    _log_beta(f"Failed {media_type} ({video_id}): HTTP {resp.status} -> {err_text[:200]}")
                    return None

                content_type = (resp.headers.get("Content-Type") or "").lower()
                total_bytes = 0
                if "application/json" in content_type:
                    payload = await resp.json(content_type=None)
                    dl_url = (
                        payload.get("download_url")
                        or payload.get("url")
                        or payload.get("audio_url")
                        or payload.get("video_url")
                        or payload.get("stream_url")
                    )
                    if not dl_url:
                        _log_beta(f"No download URL in JSON for {video_id}: {str(payload)[:200]}")
                        return None
                    _log_beta(f"Fetching stream for {video_id} from {dl_url}")
                    async with session.get(
                        dl_url,
                        headers=headers,
                        timeout=aiohttp.ClientTimeout(total=timeout_sec),
                    ) as file_resp:
                        _log_beta(f"Stream HTTP {file_resp.status} for {video_id} ({media_type})")
                        if file_resp.status != 200:
                            _log_beta(f"Stream failed for {video_id}: HTTP {file_resp.status}")
                            return None
                        with open(file_path, "wb") as f:
                            async for chunk in file_resp.content.iter_chunked(131072):
                                f.write(chunk)
                                total_bytes += len(chunk)
                else:
                    with open(file_path, "wb") as f:
                        async for chunk in resp.content.iter_chunked(131072):
                            f.write(chunk)
                            total_bytes += len(chunk)

        if os.path.exists(file_path) and os.path.getsize(file_path) > 0:
            _log_beta(f"Downloaded {media_type} ({video_id}) [{total_bytes} bytes] from Beta API Hub -> {file_path}")
            return file_path

        _log_beta(f"Empty file received for {video_id} ({media_type})")
        return None
    except Exception as e:
        _log_beta(f"Error downloading {media_type} ({video_id}) from Beta API Hub: {e}")
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception:
                pass
        return None


async def download_song(link: str) -> str:
    return await _download_from_beta_api(link=link, media_type="audio", ext="mp3", timeout_sec=300)


async def download_video(link: str) -> str:
    return await _download_from_beta_api(link=link, media_type="video", ext="mp4", timeout_sec=600)
class YouTubeAPI:
    def __init__(self):
        self.base = "https://www.youtube.com/watch?v="
        self.regex = r"(?:youtube\.com|youtu\.be)"
        self.status = "https://www.youtube.com/oembed?url="
        self.listbase = "https://youtube.com/playlist?list="
        self.reg = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")

    async def exists(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        return bool(re.search(self.regex, link))

    async def url(self, message_1: Message) -> Union[str, None]:
        messages = [message_1]
        if message_1.reply_to_message:
            messages.append(message_1.reply_to_message)
        for message in messages:
            if message.entities:
                for entity in message.entities:
                    if entity.type == MessageEntityType.URL:
                        text = message.text or message.caption
                        return text[entity.offset: entity.offset + entity.length]
            elif message.caption_entities:
                for entity in message.caption_entities:
                    if entity.type == MessageEntityType.TEXT_LINK:
                        return entity.url
        return None

    async def details(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            title = result["title"]
            duration_min = result["duration"]
            thumbnail = result["thumbnails"][0]["url"].split("?")[0]
            vidid = result["id"]
            duration_sec = int(time_to_seconds(duration_min)) if duration_min else 0
        return title, duration_min, duration_sec, thumbnail, vidid

    async def title(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["title"]

    async def duration(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["duration"]

    async def thumbnail(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            return result["thumbnails"][0]["url"].split("?")[0]

    async def video(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        try:
            downloaded_file = await download_video(link)
            if downloaded_file:
                return 1, downloaded_file
            return 0, "Video download failed"
        except Exception as e:
            return 0, f"Video download error: {e}"

    async def playlist(self, link, limit, user_id, videoid: Union[bool, str] = None):
        if videoid:
            link = self.listbase + link
        if "&" in link:
            link = link.split("&")[0]
        try:
            plist = await Playlist.get(link)
        except Exception:
            return []
        videos = plist.get("videos") or []
        ids = []
        for data in videos[:limit]:
            if not data:
                continue
            vid = data.get("id")
            if not vid:
                continue
            ids.append(vid)
        return ids

    async def track(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        results = VideosSearch(link, limit=1)
        for result in (await results.next())["result"]:
            title = result["title"]
            duration_min = result["duration"]
            vidid = result["id"]
            yturl = result["link"]
            thumbnail = result["thumbnails"][0]["url"].split("?")[0]
        track_details = {
            "title": title,
            "link": yturl,
            "vidid": vidid,
            "duration_min": duration_min,
            "thumb": thumbnail,
        }
        return track_details, vidid

    async def formats(self, link: str, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        ytdl_opts = {"quiet": True}
        ydl = yt_dlp.YoutubeDL(ytdl_opts)
        with ydl:
            formats_available = []
            r = ydl.extract_info(link, download=False)
            for format in r["formats"]:
                try:
                    if "dash" not in str(format["format"]).lower():
                        formats_available.append(
                            {
                                "format": format["format"],
                                "filesize": format.get("filesize"),
                                "format_id": format["format_id"],
                                "ext": format["ext"],
                                "format_note": format["format_note"],
                                "yturl": link,
                            }
                        )
                except Exception:
                    continue
        return formats_available, link

    async def slider(self, link: str, query_type: int, videoid: Union[bool, str] = None):
        if videoid:
            link = self.base + link
        if "&" in link:
            link = link.split("&")[0]
        a = VideosSearch(link, limit=10)
        result = (await a.next()).get("result")
        title = result[query_type]["title"]
        duration_min = result[query_type]["duration"]
        vidid = result[query_type]["id"]
        thumbnail = result[query_type]["thumbnails"][0]["url"].split("?")[0]
        return title, duration_min, thumbnail, vidid

    async def download(
        self,
        link: str,
        mystic,
        video: Union[bool, str] = None,
        videoid: Union[bool, str] = None,
        songaudio: Union[bool, str] = None,
        songvideo: Union[bool, str] = None,
        format_id: Union[bool, str] = None,
        title: Union[bool, str] = None,
    ) -> str:
        if videoid:
            link = self.base + link
        try:
            if video:
                downloaded_file = await download_video(link)
            else:
                downloaded_file = await download_song(link)
            if downloaded_file:
                return downloaded_file, True
            return None, False
        except Exception:
            return None, False


YouTube = YouTubeAPI()
