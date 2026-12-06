# 🏗️ System Architecture & Code Walkthrough

This document explains the internal design, module choices, and step-by-step execution flow of `realtime-downloads-organizer.py`.

---

## 1. Why Each Module Is Used

| Module | Role in Application | Technical Advantage |
| :--- | :--- | :--- |
| **`watchdog`** (`Observer`, `FileSystemEventHandler`) | Subscribes to native OS kernel file-system events. | Avoids expensive directory polling loops; uses near-zero CPU while idle and triggers instantaneously on file changes. |
| **`pathlib`** (`Path`) | Object-oriented file path manipulation, directory creation, and text reading. | Cross-platform path joining (`/`), clean extension/stem extraction (`.suffix`, `.stem`), and safe UTF-8 file reading. |
| **`shutil`** | Atomic file relocation (`shutil.move`). | Handles moving files reliably across directories and storage volumes where `os.rename()` or `Path.rename()` can fail. |
| **`datetime`** | Timestamp formatting and modification-time conversion. | Converts Unix epoch timestamps (`st_mtime`) into sortable `YYYYMMDD_HHMMSS` prefixes. |
| **`re`** | Regular expression pattern matching. | Prevents duplicate timestamp prefixes (`^\d{8}_\d{6}_`) if a file is re-processed. |
| **`time`** | Short polling intervals and main-thread keep-alive loop. | Enables non-blocking file-size stabilization checks while downloads complete. |
| **`logging`** | Structured console telemetry. | Provides timestamped `INFO`, `WARNING`, and `ERROR` logs without blocking I/O. |
| **`os`** | Low-level path decoding (`os.fsdecode`). | Safely normalizes event paths regardless of whether the OS emits `str` or `bytes`. |

---

## 2. Execution Lifecycle

```text
[Program Start]
       │
       ▼
1. Startup Sweep (organize_existing_files)
   ├── Iterates top-level files in ~/Downloads (is_existing=True)
   ├── Skips hidden files, temp browser files, and subdirectories
   └── Categorizes, timestamps via st_mtime, and moves each file
       │
       ▼
2. Real-Time Watcher (Observer.start)
   ├── Listens non-recursively (recursive=False) to ~/Downloads
   ├── on_created ──► Handles direct saves, screenshots, copied files
   └── on_moved   ──► Handles browser temp-to-final renames (.crdownload -> .pdf)
       │
       ▼
3. File Readiness Gate (_wait_until_ready)
   ├── Polls file byte size (st_size) every 0.5s (up to 30s)
   └── Verifies OS write-lock release via binary open("rb")
       │
       ▼
4. 3-Tier Classification (_determine_category)
   ├── Tier 1: Filename keyword match (e.g., "screenshot", "invoice")
   ├── Tier 2: Plain-text content scan (first 4,096 bytes)
   └── Tier 3: Extension lookup in EXTENSION_MAP (fallback: "Misc")
       │
       ▼
5. Collision-Safe Relocation (_get_unique_destination + shutil.move)
   ├── Prepends YYYYMMDD_HHMMSS_ (unless already prefixed)
   ├── Appends _1, _2... counter if target filename exists
   └── Moves file into ~/Downloads/<Category>/
```

---

## 3. Handling Real-World Edge Cases

### A. Browser Multi-Step Downloads (`on_created` vs. `on_moved`)
Modern browsers do not write directly to the final filename:
1. When a download starts, Chrome creates `report.pdf.crdownload` -> fires **`on_created`**. The handler sees `.crdownload` in `TEMP_EXTS` and ignores it.
2. When the download finishes, Chrome renames `report.pdf.crdownload` to `report.pdf` -> fires **`on_moved`**. The handler captures `event.dest_path` (`report.pdf`) and processes it immediately.

### B. Preventing Infinite Recursion Loops
Moving `file.pdf` from `Downloads/` into `Downloads/Documents/` modifies the file system. Two safeguards prevent the script from re-triggering on its own moves:
1. `observer.schedule(..., recursive=False)` ignores events inside subdirectories.
2. `if file_path.parent != WATCH_DIR: return` guarantees only top-level files are ever processed.

### C. File Write Locks & Race Conditions
Operating systems emit `created` events the instant a file handle is allocated—often before data finishes flushing to disk. `_wait_until_ready()` solves this by requiring two consecutive identical non-zero byte-size readings (`0.5s` apart) plus a successful binary read test before moving the file.