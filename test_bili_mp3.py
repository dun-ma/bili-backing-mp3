import subprocess
import tempfile
import unittest
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import imageio_ffmpeg

from bili_mp3 import ExportError, encode_mp3, publish_file, video_url


class VideoLinks(unittest.TestCase):
    def test_shared_short_link(self):
        destination = "https://www.bilibili.com/video/BV14y4y1F7qK/?p=3&share_source=COPY"
        with patch("bili_mp3.expand_short_url", return_value=destination) as expand:
            url = video_url(r"【寂寞的季节-哔哩哔哩】 https\://b23.tv/FssCIjB。")
        expand.assert_called_once_with("https://b23.tv/FssCIjB")
        self.assertEqual(url, "https://www.bilibili.com/video/BV14y4y1F7qK?p=3")

    def test_default_part(self):
        self.assertEqual(video_url("https://m.bilibili.com/video/av123/"),
                         "https://www.bilibili.com/video/av123?p=1")

    def test_invalid_links(self):
        for text in ["", "https://example.org/video/av1", "https://www.bilibili.com/",
                     "https://www.bilibili.com/video/av123?p=0"]:
            with self.subTest(text=text), self.assertRaises(ExportError):
                video_url(text)


class MP3Files(unittest.TestCase):
    def test_parallel_exports_preserve_both_files(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            sources = [folder / "one", folder / "two"]
            for source in sources:
                source.write_text(source.name)
            with ThreadPoolExecutor(2) as pool:
                paths = list(pool.map(lambda p: publish_file(p, folder, "伴奏"), sources))
            self.assertEqual({p.name for p in paths}, {"伴奏.mp3", "伴奏 (2).mp3"})
            self.assertEqual([p.read_text() for p in paths], ["one", "two"])

    def test_mp3_round_trip(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source.wav"
            target = Path(temp) / "成品.mp3"
            with wave.open(str(source), "wb") as audio:
                audio.setparams((1, 2, 44100, 0, "NONE", ""))
                audio.writeframes(bytes(44100 * 2))
            encode_mp3(source, target, "测试")
            # 强制使用 MP3 解封装器，验证能解码出完整时长的 PCM。
            decoded = subprocess.check_output([
                imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-f", "mp3", "-i",
                str(target), "-f", "s16le", "-",
            ])
            self.assertEqual(len(decoded), 44100 * 2)


if __name__ == "__main__":
    unittest.main()
