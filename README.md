# 视频转 MP3

**手里已经有视频文件？** 用浏览器打开 [在线转换器（本地视频模式已实测）](https://bili-backing-mp3.onrender.com/)，无需登录或安装软件。

1. 页面默认选中「B 站链接」。切换到 **本地视频**，选择电脑或手机里的视频文件。
2. 点 **转换为 MP3**。完成后页面会显示文件名和播放器，可以先试听。
3. 点 **下载 MP3**，文件会保存到浏览器的下载位置。

文件在设备上的浏览器内转换，单个文件最大 160 MiB。桌面 Chrome 已用含 AAC 音轨的 MP4 实测，下载的 MP3 可以完整播放。其他格式取决于浏览器能否解码音轨，手机端尚未实测。转换会保留视频里的所有声音，包括人声。

## 如果手里只有 B 站链接

截至 2026 年 12 月 8 日，用同一个《寂寞的季节》短链测试，结果如下。

| 使用方式 | 实际结果 |
| --- | --- |
| 在公开网页粘贴 B 站链接 | **未通过。** Render 服务能解析视频，但下载音轨时 B 站返回 HTTP 403，页面没有生成 MP3。另一托管节点读取播放页时返回 HTTP 412。 |
| 在 Mac 上运行本机版，再粘贴链接 | **已通过。** 同一短链成功生成约 3 分 35 秒的 MP3，已完整解码。本机版首次使用需要安装 Python。 |

公开网页的链接输入框仅处理 B 站投稿视频。其他来源的视频若已保存在设备上，可以使用上面的「本地视频」方式。

## 在 Mac 上打开本机网页版

1. 下载并解压项目，或用 Git 克隆到本地。电脑需安装 Python 3.11 或更高版本。[Python 下载](https://www.python.org/downloads/macos/)
2. 双击 **提取伴奏.command**，首次运行会在项目目录安装依赖。
3. 浏览器会自动打开转换页。粘贴链接，点 **转换为 MP3**，完成后点 **下载 MP3**。文件保存到浏览器的下载位置。使用期间保持启动窗口打开。

Windows 提供 **提取伴奏.bat** 双击入口，需要 Python 3.11 或更高版本。该入口尚未在 Windows 上实测。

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
