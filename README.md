# Konvert 🔄

A fast, local file converter within your terminal CLI. No file size limits, no internet required, no subscriptions.

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python) ![License](https://img.shields.io/badge/License-MIT-green) ![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

---

## ✨ Features

| Category | Formats |
|---|---|
| 🖼️ **Images** | PNG ↔ JPG / JPEG / WebP |
| 🎬 **Videos** | MP4 ↔ MOV / AVI / MKV / GIF |
| 📄 **Documents** | DOCX / PPTX / XLSX → PDF |
| 📑 **PDF** | PDF → DOCX |

- **Blazing fast image conversion** — uses [Pillow](https://pillow.readthedocs.io/) directly in Python, no external tools needed
- **Dark-mode GUI** — click Browse, pick a format, click Convert. That's it.
- **CLI with live progress bar** — pipe-friendly, scriptable, shows real-time progress
- **Non-blocking** — conversions run in a background thread so the UI never freezes
- **No size limits** — everything runs locally on your machine

---

## 🚀 Quick Start

### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 2. (Optional) Install system tools for video and document conversion

| Feature | Tool | Install |
|---|---|---|
| Video conversion | [FFmpeg](https://ffmpeg.org/download.html) | Add `ffmpeg` to PATH |
| DOCX / PPTX / XLSX → PDF | [LibreOffice](https://www.libreoffice.org/download/download-libreoffice/) | Standard installer |

> Image and PDF↔DOCX conversions work out of the box with Python packages only.

---

## 🖥️ Usage

### GUI Mode (recommended)

Double-click `konverter.py` or run:

```bash
python konverter.py
```

1. Click **Browse...** to select your input file
2. Choose the **Target Format** from the dropdown
3. Optionally change the **Save To** path
4. Click **CONVERT FILE**

### CLI Mode

```bash
python konverter.py <input_file> <output_file>
```

**Examples:**

```bash
# Convert PNG to JPG
python konverter.py photo.png photo.jpg

# Convert PNG to WebP
python konverter.py photo.png photo.webp

# Convert Word document to PDF
python konverter.py report.docx report.pdf

# Convert PDF to Word
python konverter.py document.pdf document.docx

# Convert video (requires FFmpeg)
python konverter.py video.mp4 video.mov
```

**CLI output example:**
```
Starting conversion: photo.png -> photo.jpg
[Progress] [==============================] 100%
[Status] Image conversion successful!
Conversion successfully completed!
```

---

## 📦 Requirements

### Python Packages

```
Pillow>=10.0.0
pdf2docx>=0.5.6
```

Install via:
```bash
pip install -r requirements.txt
```

### System Dependencies (optional)

- **FFmpeg** — for video conversion (MP4, MOV, AVI, etc.)
  - Windows: Download from [ffmpeg.org](https://ffmpeg.org/download.html) and add `ffmpeg.exe` to your PATH
  - macOS: `brew install ffmpeg`
  - Linux: `sudo apt install ffmpeg`

- **LibreOffice** — for Office document → PDF conversion
  - Windows: Download from [libreoffice.org](https://www.libreoffice.org/download/download-libreoffice/)
  - macOS: `brew install --cask libreoffice`
  - Linux: `sudo apt install libreoffice`

---

## 🗂️ Project Structure

```
konvert/
├── konverter.py        # Main application (GUI + CLI)
├── requirements.txt    # Python package dependencies
└── README.md           # This file
```

---

## 🛠️ How It Works

| Conversion | Engine |
|---|---|
| Image (PNG, JPG, JPEG, WebP) | [Pillow](https://pillow.readthedocs.io/) — pure Python, very fast |
| Video (MP4, MOV, AVI) | [FFmpeg](https://ffmpeg.org/) — streamed with live progress |
| Office → PDF (DOCX, PPTX, XLSX) | [LibreOffice](https://www.libreoffice.org/) — headless mode |
| PDF → DOCX | [pdf2docx](https://github.com/dothinking/pdf2docx) — page-by-page with progress |

---

## 📋 Supported Conversions

| Input Format | Output Formats |
|---|---|
| `.png` | `.jpg`, `.jpeg`, `.webp` |
| `.jpg` / `.jpeg` | `.png`, `.webp` |
| `.webp` | `.png`, `.jpg`, `.jpeg` |
| `.mp4` | `.mov`, `.avi`, `.mkv`, `.gif` |
| `.mov` | `.mp4`, `.avi`, `.mkv`, `.gif` |
| `.avi` | `.mp4`, `.mov`, `.mkv`, `.gif` |
| `.docx` | `.pdf` |
| `.pptx` | `.pdf` |
| `.xlsx` | `.pdf` |
| `.pdf` | `.docx` |

---

## 📝 License

MIT License — free to use, modify, and distribute.
