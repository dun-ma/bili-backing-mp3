"""Independent hosting entry point. Run behind a WSGI server with worker timeouts."""
import json
import mimetypes
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, quote

from bili_mp3 import ExportError, export_mp3

UI = Path(__file__).with_name("hosted")
FILES = {
    "/": UI / "index.html",
    "/app.js": UI / "app.js",
    "/encode.js": UI / "encode.js",
    "/lame.js": UI / "node_modules/lamejs/lame.min.js",
    "/LICENSE-lamejs": UI / "node_modules/lamejs/LICENSE",
}


def application(env, respond):
    def error(status, message):
        respond(status, [("Content-Type", "application/json"), ("Cache-Control", "no-store")])
        return [json.dumps({"error": message}, ensure_ascii=False).encode()]

    route = env.get("PATH_INFO", "/")
    if env.get("REQUEST_METHOD") != "GET":
        return error("405 Method Not Allowed", "仅支持 GET。")
    if route in FILES:
        path = FILES[route]
        body = path.read_bytes()
        respond("200 OK", [("Content-Type", mimetypes.guess_type(path)[0] or "text/plain"),
                           ("Content-Length", str(len(body)))])
        return [body]
    if route != "/audio":
        return error("404 Not Found", "页面不存在。")
    query = env.get("QUERY_STRING", "")
    if not query or len(query) > 8192:
        return error("400 Bad Request", "请粘贴 B 站视频链接。")
    if env.get("HTTP_SEC_FETCH_SITE") == "cross-site":
        return error("403 Forbidden", "请从本站转换页面打开。")
    link = parse_qs(query).get("link", [""])[0]
    with TemporaryDirectory() as temp:
        try:
            path = export_mp3(link, temp, lambda _: None, public_service=True)
            audio = path.read_bytes()
        except (ExportError, OSError, RuntimeError):
            return error("422 Unprocessable Entity", "未能取得此音轨。请确认视频公开且不超过 15 分钟，或选择本地文件。")
    respond("200 OK", [("Content-Type", "audio/mpeg"), ("Content-Length", str(len(audio))),
                       ("X-Title", quote(path.stem, safe="")), ("Cache-Control", "no-store")])
    return [audio]
