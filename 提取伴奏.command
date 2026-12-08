#!/bin/zsh
set -eu
cd -- "${0:A:h}"

if ! command -v python3 >/dev/null || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then
  echo "请先安装 Python 3.11 或更高版本，再双击本文件。"
  echo "https://www.python.org/downloads/macos/"
  exit 1
fi
if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -c 'import yt_dlp, imageio_ffmpeg, certifi' 2>/dev/null; then
  echo "首次使用，正在安装音频工具…"
  .venv/bin/python -m pip install -r requirements.txt
fi
.venv/bin/python bili_mp3.py
open "$HOME/Downloads/B站伴奏"
