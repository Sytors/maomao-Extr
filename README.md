<p align="center"><img src="cat_peek.png" width="160" alt="文字提取图标" /></p>

<h1 align="center">文字提取 (maomao-Extr)</h1>

<p align="center">
  一个基于 RapidOCR 的轻量级本地离线截图识字小工具，支持快捷键框选、自动写入剪贴板、完全离线且零 API 费用。
</p>

## 直接下载使用（推荐）

无需安装 Python 环境，下载后双击即可运行：

- 前往 [Releases 页面](https://github.com/Sytors/maomao-Extr/releases/latest) 查看最新版本
- 或直接下载 `v1.0.0` 可执行文件：[maomao-Extr.exe](https://github.com/Sytors/maomao-Extr/releases/download/v1.0.0/maomao-Extr.exe)

## 主要功能

- **完全离线**：内置 RapidOCR (ONNX Runtime) 本地推理，断网可用，零 API 费用。
- **全局快捷键**：按 `Alt + Q`（或点击小窗按钮）进入全屏框选模式，按 `Esc` 取消。
- **即截即粘**：框选松手后自动识别纯文本并复制到剪贴板，直接 `Ctrl + V` 粘贴。
- **高分屏适配**：内置 Windows DPI 缩放适配，避免高分屏缩放导致的框选偏移。

## 从源码运行

```bash
git clone https://github.com/Sytors/maomao-Extr.git
cd maomao-Extr
pip install rapidocr-onnxruntime pillow pyperclip keyboard numpy
python ocr_snip.py
```

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。
