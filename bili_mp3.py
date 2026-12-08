"""将 B 站分享链接中的视频原声保存为 MP3。"""

import argparse
import os
import re
import shutil
import ssl
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

import certifi
import imageio_ffmpeg
from yt_dlp import YoutubeDL
from yt_dlp.extractor.bilibili import BiliBiliIE
from yt_dlp.utils import DownloadError, sanitize_filename


VIDEO_HOSTS = {"www.bilibili.com", "bilibili.com", "m.bilibili.com"}
DEFAULT_OUTPUT = Path.home() / "Downloads" / "B站伴奏"


class ExportError(Exception):
    pass


class KeepRedirect(HTTPRedirectHandler):
    """读取短链的 Location，以便先核对视频地址。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def expand_short_url(url):
    https = HTTPSHandler(context=ssl.create_default_context(cafile=certifi.where()))
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"}, method="HEAD")
    try:
        with build_opener(KeepRedirect, https).open(request, timeout=20):
            raise ExportError("短链没有跳转到视频，请复制视频页面的完整链接。")
    except HTTPError as exc:
        with exc:
            if exc.code in (301, 302, 303, 307, 308) and exc.headers.get("Location"):
                return urljoin(url, exc.headers["Location"])
            raise ExportError(f"打开短链失败（HTTP {exc.code}），请检查链接或稍后再试。") from exc
    except (URLError, TimeoutError) as exc:
        raise ExportError(f"无法访问 B 站短链，请检查网络。{exc}") from exc


def video_url(share):
    share = share.replace(r"\:", ":")
    match = re.search(r"""https?://[^\s<>"'【】（）。，、！？]+""", share, re.I)
    if not match:
        raise ExportError("请粘贴 B 站视频链接，或带链接的整段分享文本。")
    try:
        url = urlsplit(match.group().rstrip(".,;!?)］]"))
        page = parse_qs(url.query).get("p", [None])[0]
        if url.netloc.lower() == "b23.tv" and re.fullmatch(r"/[A-Za-z0-9]+/?", url.path):
            url = urlsplit(expand_short_url("https://b23.tv" + url.path))
            page = page or parse_qs(url.query).get("p", [None])[0]
    except ValueError as exc:
        raise ExportError("链接格式有误，请重新复制。") from exc
    if url.netloc.lower() not in VIDEO_HOSTS:
        raise ExportError("仅支持 b23.tv 短链和 bilibili.com 视频链接。")
    video = re.fullmatch(r"/video/(BV[A-Za-z0-9]{10}|av[0-9]+)/?", url.path, re.I)
    if not video:
        raise ExportError("请使用含 BV 号或 av 号的普通投稿视频链接。")
    if page is not None and not re.fullmatch("[1-9][0-9]*", page):
        raise ExportError("分 P 编号必须为正整数。")
    return f"https://www.bilibili.com/video/{video[1]}?p={page or '1'}"


def encode_mp3(source, target, title):
    ffmpeg = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
    result = subprocess.run([
        ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error",
        "-i", str(source), "-map", "0:a:0", "-vn", "-map_metadata", "-1",
        "-c:a", "libmp3lame", "-q:a", "2", "-metadata", f"title={title}", str(target),
    ], capture_output=True)
    if result.returncode:
        detail = result.stderr.decode(errors="replace").strip()
        raise ExportError(f"音频转码失败。{detail}")


def publish_file(source, folder, stem):
    # 独占预留文件名，再用同一卷上已完成的 MP3 替换它。
    index = 1
    while True:
        suffix = "" if index == 1 else f" ({index})"
        path = folder / f"{stem}{suffix}.mp3"
        try:
            path.touch(exist_ok=False)
        except FileExistsError:
            index += 1
            continue
        try:
            os.replace(source, path)
        except OSError:
            path.unlink()
            raise
        return path


class PublicBiliVideoIE(BiliBiliIE):
    """Include the alternate audio URLs returned by the public player."""
    @classmethod
    def ie_key(cls):
        return BiliBiliIE.ie_key()

    def extract_formats(self, play_info):
        formats = super().extract_formats(play_info)
        audio = ((play_info or {}).get("dash") or {}).get("audio") or []
        by_url = {f.get("url"): f for f in formats if f.get("vcodec") == "none"}
        for track in audio:
            primary = by_url.get(track.get("baseUrl") or track.get("base_url"))
            if not primary:
                continue
            backups = track.get("backupUrl") or track.get("backup_url") or []
            for index, backup in enumerate(dict.fromkeys(backups), start=1):
                if backup != primary["url"] and backup.startswith("https://"):
                    formats.append({**primary, "url": backup,
                                    "format_id": f"{primary['format_id']}-backup{index}",
                                    "source_preference": -index - 1})
        return formats


def export_mp3(share, folder=DEFAULT_OUTPUT, status=print, *, public_service=False):
    status("正在解析视频链接…")
    url = video_url(share)
    folder = Path(folder).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".bili-mp3-", dir=folder) as temp:
        work = Path(temp)
        options = {
            "format": "bestaudio/best[acodec!=none]",
            "paths": {"home": str(work)},
            "outtmpl": "source.%(ext)s",
            "noplaylist": True, "playlistend": 1, "quiet": True, "noprogress": True,
            "socket_timeout": 25, "retries": 2, "cachedir": False,
        }
        if public_service:
            from yt_dlp.utils import match_filter_func
            options.update({
                "match_filter": match_filter_func("duration <= 900 & !is_live"),
                "max_filesize": 80 * 1024 * 1024,
                "allowed_extractors": ["BiliBili"],
                "check_formats": "selected",
                "playlist_items": "1",
            })
        status("正在获取视频音轨…")
        try:
            with YoutubeDL(options) as downloader:
                if public_service:
                    downloader.add_info_extractor(PublicBiliVideoIE())
                info = downloader.extract_info(url, download=True, ie_key=BiliBiliIE.ie_key())
                if not info or info.get("_type") in ("playlist", "multi_video"):
                    raise ExportError("此链接未返回单段音轨，请选择一个具体的视频分 P。")
                source = Path(downloader.prepare_filename(info))
        except DownloadError as exc:
            raise ExportError(f"B 站音轨获取失败。{exc}") from exc
        if public_service and not source.is_file():
            raise ExportError("此视频不支持公开提取，或超过 15 分钟 / 80 MB 限制。")
        title = info.get("title") or info["id"]
        status(f"正在转换 MP3 · {title}")
        target = work / "audio.mp3"
        encode_mp3(source, target, title)
        safe_title = sanitize_filename(title, is_id=False).strip(" .")
        safe_title = safe_title.encode("utf-8")[:160].decode("utf-8", errors="ignore")
        return publish_file(target, folder, f"{safe_title or 'B站音频'} [{info['id']}]")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("share", nargs="?", help="视频链接或完整分享文本")
    parser.add_argument("-o", "--output", type=Path, default=DEFAULT_OUTPUT, help="MP3 保存目录")
    args = parser.parse_args()
    try:
        share = args.share if args.share is not None else input("粘贴 B 站视频链接或分享文本：")
        path = export_mp3(share, args.output)
    except (ExportError, OSError, RuntimeError, EOFError) as exc:
        parser.exit(1, f"导出失败：{exc}\n")
    except KeyboardInterrupt:
        parser.exit(130, "\n已取消导出。\n")
    print(f"已保存：{path}")


if __name__ == "__main__":
    main()
