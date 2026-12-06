# 🗂️ Real-Time Downloads Organizer

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)
![Watchdog](https://img.shields.io/badge/Library-Watchdog-green)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![License](https://img.shields.io/badge/License-MIT-yellow)

An event-driven Python automation daemon that keeps your `Downloads` folder clean in real time. Using OS-level file-system events (`watchdog`) and modern path handling (`pathlib`), it automatically classifies both incoming and pre-existing files by **content keywords** and **file extensions**, prepends chronological timestamps, and routes them into structured directories.

---

## ✨ Key Features

* **⚡ Real-Time Event Monitoring:** Hooks directly into native OS file-system events (Windows `ReadDirectoryChangesW`, macOS `FSEvents`, Linux `inotify`) for instant response with near-zero idle CPU overhead.
* **🧹 Startup Legacy Sweep:** Automatically scans and organizes files already sitting in your `Downloads` folder on launch while preserving their original download timestamps (`st_mtime`).
* **🧠 3-Tier Smart Categorization:**
  1. **Filename Keyword Detection:** Routes files like `Screenshot_2026.png` or `Amazon_Invoice.pdf` into dedicated folders (`Screenshots/`, `Finance_Receipts/`) before checking generic extensions.
  2. **Content Inspection:** Safely scans the first 4 KB of plain-text files (`.txt`, `.csv`, `.md`, `.json`, `.log`) for contextual keywords.
  3. **Extension Mapping:** Falls back to organized categories (`Installers`, `Documents`, `Images`, `Archives`, `Audio_Video`, `Code`, `Misc`).
* **🛡️ Browser Download & Lock Protection:** Detects active browser temp files (`.crdownload`, `.part`, `.tmp`) and polls file-size stabilization before moving to prevent file corruption.
* **🔁 Idempotent Timestamp Naming:** Prepends `YYYYMMDD_HHMMSS_` to filenames for chronological sorting, skips already-timestamped files via regex, and resolves same-second collisions (`_1`, `_2`).

---

## 📂 Output Directory Structure

```text
Downloads/
├── Archives/          # .zip, .tar, .gz, .rar, .7z
├── Audio_Video/       # .mp4, .mkv, .mov, .mp3, .wav, .flac
├── Code/              # .py, .js, .html, .css, .json, .yaml, .sh
├── Documents/         # .pdf, .docx, .xlsx, .pptx, .txt, .csv, .md
├── Finance_Receipts/  # Keyword-matched: invoice, receipt, statement, tax
├── Images/            # .jpg, .jpeg, .png, .gif, .webp, .svg, .heic
├── Installers/        # .exe, .msi, .dmg, .pkg, .deb, .rpm, .appimage
├── Screenshots/       # Keyword-matched: screenshot, capture, snip
├── Work_Projects/     # Keyword-matched: report, proposal, q1-q4, presentation
└── Misc/              # Unmatched file types
```

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/harshthakran25/Realtime-Downloads-Organizer.git
cd Realtime-Downloads-Organizer
```

### 2. Install Dependencies
```bash
python -m venv .venv
# Activate on Windows:
.venv\Scripts\activate
# Activate on macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Run the Organizer
```bash
python realtime-downloads-organizer.py
```
Press `Ctrl + C` in the terminal to stop monitoring cleanly.

---

## 🔄 Deploying as an Always-Active Background Service

To keep the organizer running continuously across system reboots:

* **Windows (Task Scheduler):** Create a task triggered **At log on** running `pythonw.exe` with argument `"C:\path\to\realtime-downloads-organizer.py"` (runs silently with no console window).
* **macOS (`launchd`):** Add a `.plist` agent in `~/Library/LaunchAgents/` with `RunAtLoad` and `KeepAlive` set to `true`, then run `launchctl load`.
* **Linux (`systemd`):** Create a user unit at `~/.config/systemd/user/download-organizer.service` with `Restart=always`, then run `systemctl --user enable --now download-organizer.service`.

---

## 📖 Documentation

For a deep dive into the event lifecycle, file-lock handling, and classification pipeline, see **[ARCHITECTURE.md](ARCHITECTURE.md)**.

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.