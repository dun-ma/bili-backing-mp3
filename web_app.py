"""在本机浏览器中使用 B 站音频转换。"""
import argparse
import json
import shutil
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, quote, urlsplit

from bili_mp3 import ExportError, export_mp3

WEB = Path(__file__).with_name("web")
BUSY = threading.BoundedSemaphore(2)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def send_file_headers(self, code, mime, size, title=None):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if title:
            self.send_header("X-Title", quote(title, safe=""))
        self.end_headers()

    def problem(self, code, message):
        data = json.dumps({"error": message}, ensure_ascii=False).encode()
        self.send_file_headers(code, "application/json", len(data))
        self.wfile.write(data)

    def do_GET(self):
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != host or self.headers.get("Sec-Fetch-Site") == "cross-site" and self.path.startswith("/audio"):
            return self.problem(403, "请从本机转换页面打开。")
        url = urlsplit(self.path)
        if url.path in ("/", "/app.js"):
            name, mime = ("index.html", "text/html; charset=utf-8") if url.path == "/" else ("app.js", "application/javascript")
            data = (WEB / name).read_bytes()
            self.send_file_headers(200, mime, len(data))
            self.wfile.write(data)
            return
        if url.path != "/audio":
            return self.problem(404, "页面不存在。")
        link = parse_qs(url.query).get("link", [""])[0]
        if len(link) > 2048:
            return self.problem(400, "链接过长。")
        if not BUSY.acquire(blocking=False):
            return self.problem(429, "正在处理其他链接，请稍后再试。")
        try:
            with TemporaryDirectory() as folder:
                try:
                    path = export_mp3(link, folder, status=lambda _: None)
                except (ExportError, OSError, RuntimeError) as exc:
                    return self.problem(422, str(exc))
                self.send_file_headers(200, "audio/mpeg", path.stat().st_size, path.stem)
                with path.open("rb") as source:
                    shutil.copyfileobj(source, self.wfile)
        finally:
            BUSY.release()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        address = f"http://127.0.0.1:{server.server_port}/"
        print(address, flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        server.serve_forever()
