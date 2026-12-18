import ctypes
import os
import sys
import threading
import tkinter as tk
import numpy as np
import keyboard
import pyperclip
from PIL import Image, ImageDraw, ImageGrab, ImageTk
from rapidocr_onnxruntime import RapidOCR

# 无控制台 exe 模式下防止日志/第三方库写入 None 流报错
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

# 解决 Windows 笔记本 125%/150% 缩放导致的截图偏移问题
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def resource_path(rel_path: str) -> str:
    """兼容源码运行与 PyInstaller 单文件打包后的资源路径。"""
    base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, rel_path)


TRANSPARENT_KEY = "#010203"
TRANSPARENT_RGB = (1, 2, 3)
CARD_BG = "#262250"
CARD_BORDER = "#C7BFF6"
CARD_DASH = "#6F67A8"
OUTLINE_MATTE_RGB = (246, 244, 252)


def build_peeking_window_bg(win_w: int, card_top: int, card_h: int, peek_path: str) -> Image.Image:
    """合成透明背景 + 上方猫猫露头 + 下方深蓝紫圆角卡片。"""
    total_h = card_top + card_h
    canvas = Image.new("RGBA", (win_w, total_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # 先贴猫猫露头（放在卡片顶部边缘处，让头发与下巴自然搭在卡片上沿，不遮住嘴巴）
    if os.path.exists(peek_path):
        cat = Image.open(peek_path).convert("RGBA")
        cat_w = min(196, win_w - 40)
        cat_h = round(cat.height * cat_w / cat.width)
        cat = cat.resize((cat_w, cat_h), Image.Resampling.LANCZOS)
        cat_x = (win_w - cat_w) // 2
        cat_y = max(0, card_top - cat_h + 3)
        canvas.alpha_composite(cat, (cat_x, cat_y))

    # 绘制配套原图配色的深蓝紫圆角卡片（盖住猫猫最底缘 6px，形成自然露头遮挡感）
    pad_x = 6
    x0, y0 = pad_x, card_top
    x1, y1 = win_w - pad_x - 1, total_h - 6
    draw.rounded_rectangle(
        (x0, y0, x1, y1),
        radius=16,
        fill=(38, 34, 80, 255),
        outline=(199, 191, 246, 255),
        width=2,
    )

    # 内侧柔和装饰边框线
    draw.rounded_rectangle(
        (x0 + 6, y0 + 6, x1 - 6, y1 - 6),
        radius=12,
        outline=(111, 103, 168, 170),
        width=1,
    )

    # 针对 Windows Tkinter 1-bit 透明键做抗锯齿边缘去白边处理
    arr = np.array(canvas, dtype=np.uint8)
    alpha = arr[..., 3]
    out = np.zeros((total_h, win_w, 3), dtype=np.uint8)
    opaque_mask = alpha >= 190

    a_f = (alpha[opaque_mask].astype(np.float32) / 255.0)[:, None]
    fg = arr[opaque_mask, :3].astype(np.float32)
    matte = np.array(OUTLINE_MATTE_RGB, dtype=np.float32)
    blended = np.clip(fg * a_f + matte * (1.0 - a_f), 0, 255).astype(np.uint8)

    out[~opaque_mask] = TRANSPARENT_RGB
    out[opaque_mask] = blended
    return Image.fromarray(out, mode="RGB")


class OCRSnipTool:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("猫猫识字小窗")

        icon_path = resource_path(os.path.join("assets", "app_icon.ico"))
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except Exception:
                pass

        self.win_w = 316
        self.card_top = 134
        self.card_h = 148
        self.win_h = self.card_top + self.card_h

        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)  # 窗口置顶，方便随时看状态
        self.root.configure(bg=TRANSPARENT_KEY)
        try:
            self.root.attributes("-transparentcolor", TRANSPARENT_KEY)
        except Exception:
            pass

        # 居中偏上显示，避免猫猫耳朵贴到屏幕顶部外侧
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        pos_x = max(20, (screen_w - self.win_w) // 2)
        pos_y = max(40, (screen_h - self.win_h) // 3)
        self.root.geometry(f"{self.win_w}x{self.win_h}+{pos_x}+{pos_y}")

        self.ocr = None
        self.is_capturing = False
        self._drag_x = 0
        self._drag_y = 0

        # 绘制猫猫露头 + 卡片底图
        peek_path = resource_path(os.path.join("assets", "cat_peek.png"))
        bg_pil = build_peeking_window_bg(self.win_w, self.card_top, self.card_h, peek_path)
        self.bg_photo = ImageTk.PhotoImage(bg_pil)

        self.bg_canvas = tk.Canvas(
            self.root,
            width=self.win_w,
            height=self.win_h,
            bg=TRANSPARENT_KEY,
            highlightthickness=0,
            bd=0,
        )
        self.bg_canvas.pack(fill="both", expand=True)
        self.bg_canvas.create_image(0, 0, anchor="nw", image=self.bg_photo)

        # 右上角关闭按钮
        self.close_btn = tk.Label(
            self.root,
            text="✕",
            bg=CARD_BG,
            fg="#B7AFE6",
            font=("微软雅黑", 10, "bold"),
            cursor="hand2",
            padx=4,
            pady=0,
        )
        self.close_btn.place(x=self.win_w - 34, y=self.card_top + 11)
        self.close_btn.bind("<Button-1>", lambda _e: self.on_close())
        self.close_btn.bind("<Enter>", lambda _e: self.close_btn.config(fg="#FF79A8"))
        self.close_btn.bind("<Leave>", lambda _e: self.close_btn.config(fg="#B7AFE6"))

        # 卡片内容区域
        self.title_label = tk.Label(
            self.root,
            text="快捷键：Alt + Q  框选识字",
            bg=CARD_BG,
            fg="#F6F3FF",
            font=("微软雅黑", 11, "bold"),
        )
        self.title_label.place(x=self.win_w // 2, y=self.card_top + 38, anchor="center")

        self.status_var = tk.StringVar(value="正在加载离线 OCR 模型...")
        self.status_label = tk.Label(
            self.root,
            textvariable=self.status_var,
            bg=CARD_BG,
            fg="#C8C0EE",
            font=("微软雅黑", 9),
            wraplength=self.win_w - 42,
        )
        self.status_label.place(x=self.win_w // 2, y=self.card_top + 68, anchor="center")

        self.btn = tk.Button(
            self.root,
            text="也可以点我立即框选",
            command=self.trigger_capture,
            state="disabled",
            bg="#6D63C5",
            fg="#FFFFFF",
            activebackground="#8379DC",
            activeforeground="#FFFFFF",
            disabledforeground="#9A93C4",
            relief="flat",
            bd=0,
            padx=16,
            pady=5,
            font=("微软雅黑", 9, "bold"),
            cursor="hand2",
        )
        self.btn.place(x=self.win_w // 2, y=self.card_top + 108, anchor="center")

        # 支持按住猫猫或卡片空白区域拖动小窗
        for widget in (self.bg_canvas, self.title_label, self.status_label):
            widget.bind("<ButtonPress-1>", self._start_drag)
            widget.bind("<B1-Motion>", self._do_drag)

        # 后台加载模型，防止窗口卡死
        threading.Thread(target=self._init_ocr, daemon=True).start()

        # 注册全局快捷键
        keyboard.add_hotkey("alt+q", self._schedule_capture)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _start_drag(self, event):
        self._drag_x = event.x_root - self.root.winfo_x()
        self._drag_y = event.y_root - self.root.winfo_y()

    def _do_drag(self, event):
        new_x = event.x_root - self._drag_x
        new_y = event.y_root - self._drag_y
        self.root.geometry(f"+{new_x}+{new_y}")

    def _schedule_capture(self):
        self.root.after(0, self.trigger_capture)

    def _init_ocr(self):
        try:
            self.ocr = RapidOCR()
        except Exception as exc:
            msg = f"模型加载失败：{exc}"
            self.root.after(0, lambda: self.status_var.set(msg))
            return
        self.root.after(0, self._on_ocr_ready)

    def _on_ocr_ready(self):
        self.status_var.set("就绪！按 Alt + Q 开始框选（Esc 取消）")
        self.btn.config(state="normal")

    def trigger_capture(self):
        if self.ocr is None or self.is_capturing:
            return
        self.is_capturing = True
        self.root.withdraw()  # 截图时先藏起小窗口

        # 全屏半透明遮罩层
        self.overlay = tk.Toplevel(self.root)
        self.overlay.attributes("-fullscreen", True)
        self.overlay.attributes("-alpha", 0.25)
        self.overlay.attributes("-topmost", True)
        self.overlay.configure(bg="black")

        self.canvas = tk.Canvas(
            self.overlay, cursor="cross", bg="black", highlightthickness=0
        )
        self.canvas.pack(fill="both", expand=True)

        self.start_x = self.start_y = 0
        self.rect = None

        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.overlay.bind("<Escape>", self._cancel_capture)

    def _on_press(self, event):
        self.start_x, self.start_y = event.x_root, event.y_root
        self.rect = self.canvas.create_rectangle(
            event.x, event.y, event.x, event.y, outline="#00FF7F", width=2
        )

    def _on_drag(self, event):
        if self.rect:
            self.canvas.coords(
                self.rect,
                self.start_x - self.overlay.winfo_rootx(),
                self.start_y - self.overlay.winfo_rooty(),
                event.x,
                event.y,
            )

    def _cancel_capture(self, event=None):
        self.overlay.destroy()
        self.root.deiconify()
        self.is_capturing = False
        self.status_var.set("已取消，按 Alt + Q 重新框选")

    def _on_release(self, event):
        x1, x2 = sorted([self.start_x, event.x_root])
        y1, y2 = sorted([self.start_y, event.y_root])

        self.overlay.destroy()
        self.root.deiconify()
        self.is_capturing = False

        # 防止误点极小区域
        if x2 - x1 < 10 or y2 - y1 < 10:
            self.status_var.set("框选区域太小，请重试")
            return

        self.status_var.set("正在识别文字...")
        # 延迟 120ms 等遮罩彻底消失再抓屏
        self.root.after(120, lambda: self._grab_and_ocr((x1, y1, x2, y2)))

    def _grab_and_ocr(self, bbox):
        img = ImageGrab.grab(bbox=bbox)
        threading.Thread(target=self._run_ocr, args=(img,), daemon=True).start()

    def _run_ocr(self, img):
        result, _ = self.ocr(np.array(img))
        if not result:
            self.root.after(0, lambda: self.status_var.set("未识别到文字，换个范围试试"))
            return

        text = "\n".join(line[1] for line in result)
        self.root.after(0, self._copy_and_update, text)

    def _copy_and_update(self, text):
        copied = False
        error_msg = ""
        try:
            pyperclip.copy(text)
            copied = pyperclip.paste().replace("\r\n", "\n") == text.replace("\r\n", "\n")
        except Exception as exc:
            error_msg = str(exc)

        if not copied:
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(text)
                self.root.update()
                copied = self.root.clipboard_get().replace("\r\n", "\n") == text.replace("\r\n", "\n")
            except Exception as exc:
                error_msg = str(exc)

        preview = text.replace("\n", " ")[:18]
        if copied:
            self.status_var.set(f"已复制 {len(text)} 字：{preview}...")
        else:
            self.status_var.set(f"识别完成但复制失败：{error_msg or '剪贴板无权限'}")

    def on_close(self):
        keyboard.unhook_all()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    OCRSnipTool().run()
