<p align="center"><img src="cat_peek.png" width="160" alt="文字提取图标" /></p>

<h1 align="center">文字提取 (maomao-Extr)</h1>

<p align="center">
  一个基于 RapidOCR 的轻量级本地离线截图识字小工具，支持快捷键框选、自动写入剪贴板、完全离线且零 API 费用。
</p>

## 直接下载使用（推荐）

无需安装 Python 环境，下载后双击即可运行：

- 前往 [Releases 页面](https://github.com/Sytors/maomao-Extr/releases/latest) 查看最新版本
- 或直接下载 `v1.0.0` 可执行文件：[maomao-Extr.exe](https://github.com/Sytors/maomao-Extr/releases/download/v1.0.0/maomao-Extr.exe)
## 效果演示

1. **待机主界面**：桌面悬浮小窗，显示快捷键 `Alt + Q` 提示与“立即框选”按钮，点击或按下快捷键即可开始识字。

<p align="left"><img src="df693d85-d602-4074-9033-5e39ee17503c.png" width="360" alt="悬浮主界面" /></p>

2. **框选文字过程**：进入全屏框选模式后，拖出绿色选框框选需要识别的屏幕文字区域。

![框选文字过程](86359573-3b97-40a1-9592-1eda452901cb.png)

3. **识别结果对比**：松手后瞬间完成本地 OCR 识别并自动写入剪贴板（提示“已复制 335 字”），可直接 `Ctrl + V` 粘贴使用。

![识别结果对比](e75eb95e-980e-46dc-9134-201ecbc89ade.png)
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
