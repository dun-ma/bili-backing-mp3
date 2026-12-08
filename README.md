# B 站伴奏 MP3

把 B 站伴奏视频的音轨保存为 MP3。可以粘贴手机复制的整段分享文本、`b23.tv` 短链，或带 BV / av 号的视频网址。视频里的声音会完整保留，有人声的视频也会保留人声。

网页版提供两种输入。选择 **本地视频** 可以把电脑或手机中浏览器可解码的文件转成 MP3（单文件上限 160 MB）。文件在设备内处理。B 站链接需要服务端能正常访问原视频，目前公共 Sites 节点在测试中收到了 HTTP 412。

## 在 Mac 上打开本机网页版

1. 下载并解压项目，或用 Git 克隆到本地。电脑需安装 Python 3.11 或更高版本。[Python 下载](https://www.python.org/downloads/macos/)
2. 双击 **提取伴奏.command**，首次运行会在项目目录安装依赖。
3. 浏览器会自动打开转换页。粘贴链接，点 **转换为 MP3**，完成后点 **下载 MP3**。文件保存到浏览器的下载位置。使用期间保持启动窗口打开。

Windows 用户安装 Python 3.11 或以上版本后，双击 **提取伴奏.bat** 即可打开同一网页。

例如，下面这段可以整行粘贴。

```text
【寂寞的季节陶喆完整版伴奏伴奏合拍-哔哩哔哩】 https://b23.tv/FssCIjB
```

## 命令行

在项目目录下执行（macOS / Linux）。

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python bili_mp3.py "https://b23.tv/FssCIjB" -o ./downloads
```

Windows 的 PowerShell 可以使用以下命令。

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe bili_mp3.py "https://b23.tv/FssCIjB" -o .\downloads
```

省略链接会出现粘贴提示。省略 `-o` 时，MP3 保存在用户目录下的 `Downloads/B站伴奏`。多 P 视频默认提取第 1 P，也可以在视频网址末尾指定 `?p=2`。文件名包含标题和视频编号，重复导出会自动添加序号。

项目使用 yt-dlp 获取公开音轨，再用 FFmpeg 编码为可变码率 MP3。优先使用系统的 FFmpeg，常见平台也可直接使用 imageio-ffmpeg 自带的版本。如果某个公开视频突然无法解析，可先在项目虚拟环境中执行 `python -m pip install -U yt-dlp`。遇到视频下架或访问受限时，可先在浏览器中确认该链接能正常播放。[yt-dlp](https://github.com/yt-dlp/yt-dlp) · [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg)

## 独立托管

仓库根目录的 Dockerfile 将网页、B 站解析和 MP3 编码部署在同一服务。端口通过 `PORT` 设置，默认 8080。线上 B 站模式限制单段 15 分钟、源文件 80 MB，最多两个并行请求处理进程。上线后需从真实公网入口验证源站可访问性。选择本地视频时使用浏览器解码和编码，无需向服务端发送文件。
