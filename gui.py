"""B 站伴奏 MP3 的桌面入口。"""
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from bili_mp3 import DEFAULT_OUTPUT, export_mp3


class ExportWindow:
    def __init__(self, root):
        self.root = root
        root.title("B 站伴奏 MP3")
        root.minsize(500, 260)
        box = ttk.Frame(root, padding=24)
        box.pack(fill="both", expand=True)
        box.columnconfigure(0, weight=1)
        self.folder = DEFAULT_OUTPUT
        self.result = None
        self.events = queue.Queue()
        self.busy = False

        ttk.Label(box, text="B 站视频链接或分享文本").grid(row=0, column=0, sticky="w")
        self.entry = ttk.Entry(box, width=48)
        self.entry.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 14))
        self.entry.focus_set()
        self.location = ttk.Label(box, text=str(self.folder), wraplength=360)
        self.location.grid(row=2, column=0, sticky="w")
        self.choose = ttk.Button(box, text="更改保存位置", command=self.choose_folder)
        self.choose.grid(row=2, column=1, sticky="e")
        self.save = ttk.Button(box, text="保存 MP3", command=self.start)
        self.save.grid(row=3, column=0, columnspan=2, sticky="ew", pady=14)
        self.status = tk.StringVar()
        ttk.Label(box, textvariable=self.status, wraplength=445).grid(
            row=4, column=0, columnspan=2, sticky="w")
        self.show = ttk.Button(box, text="打开所在文件夹", command=self.reveal)
        self.show.grid(row=5, column=0, sticky="w", pady=(8, 0))
        self.show.grid_remove()
        root.bind("<Return>", lambda event: self.start() if event.widget == self.entry else None)
        root.protocol("WM_DELETE_WINDOW", self.close)

    def choose_folder(self):
        folder = filedialog.askdirectory(parent=self.root, title="MP3 保存位置",
                                         initialdir=self.folder if self.folder.is_dir() else Path.home())
        if folder:
            self.folder = Path(folder)
            self.location.configure(text=folder)

    def start(self):
        if self.busy:
            return
        share = self.entry.get().strip()
        if not share:
            self.status.set("请先粘贴视频链接。")
            self.entry.focus_set()
            return
        self.busy = True
        self.show.grid_remove()
        self.result = None
        for widget in (self.entry, self.choose, self.save):
            widget.state(["disabled"])
        self.status.set("正在解析视频链接…")
        threading.Thread(target=self.convert, args=(share, self.folder), daemon=True).start()
        self.root.after(80, self.poll)

    def convert(self, share, folder):
        try:
            path = export_mp3(share, folder, lambda msg: self.events.put(("status", msg)))
        except Exception as exc:
            self.events.put(("error", str(exc)))
        else:
            self.events.put(("done", path))

    def poll(self):
        while True:
            try:
                kind, value = self.events.get_nowait()
            except queue.Empty:
                self.root.after(80, self.poll)
                return
            if kind == "status":
                self.status.set(value)
                continue
            self.busy = False
            for widget in (self.entry, self.choose, self.save):
                widget.state(["!disabled"])
            if kind == "done":
                self.result = value
                self.status.set(f"已保存：{value.name}")
                self.show.grid()
            else:
                self.status.set(f"导出失败：{value}")
            return

    def reveal(self):
        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", "-R", str(self.result)])
            elif os.name == "nt":
                os.startfile(self.result.parent)
            else:
                subprocess.Popen(["xdg-open", str(self.result.parent)])
        except OSError as exc:
            self.status.set(f"文件位于 {self.result}。打开文件夹失败：{exc}")

    def close(self):
        if self.busy:
            self.status.set("正在导出，请完成后关闭窗口。")
        else:
            self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    ExportWindow(root)
    root.mainloop()
