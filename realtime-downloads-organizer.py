import os
import re
import time
import shutil
import logging
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%H:%M:%S",
)

# 1. Configuration: Paths and Rules
WATCH_DIR = Path.home() / "Downloads"

EXTENSION_MAP = {
    "Installers": {".exe", ".msi", ".dmg", ".pkg", ".deb", ".rpm", ".appimage"},
    "Documents": {".pdf", ".docx", ".doc", ".xlsx", ".xls", ".pptx", ".txt", ".csv", ".md"},
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".heic"},
    "Archives": {".zip", ".tar", ".gz", ".rar", ".7z"},
    "Audio_Video": {".mp4", ".mkv", ".mov", ".mp3", ".wav", ".flac"},
    "Code": {".py", ".js", ".html", ".css", ".json", ".yaml", ".yml", ".sh"},
}

KEYWORD_MAP = {
    "Screenshots": ["screenshot", "screen shot", "capture", "snip"],
    "Finance_Receipts": ["invoice", "receipt", "statement", "tax", "billing"],
    "Work_Projects": ["report", "proposal", "q1", "q2", "q3", "q4", "presentation"],
}

# Plain-text extensions safe to scan for keywords (first 4 KB only)
TEXT_READABLE_EXTS = {".txt", ".md", ".csv", ".json", ".log", ".py", ".html"}

# Temporary extensions created by browsers during active downloads
TEMP_EXTS = {".crdownload", ".part", ".tmp", ".download"}

# Pattern to detect if a file already has a YYYYMMDD_HHMMSS_ prefix
TIMESTAMP_PREFIX_RE = re.compile(r"^\d{8}_\d{6}_")


class DownloadOrganizerHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory:
            self._process_file(Path(os.fsdecode(event.src_path)), is_existing=False)

    def on_moved(self, event):
        # Browsers download to a temp file and rename/move it upon completion
        if not event.is_directory:
            self._process_file(Path(os.fsdecode(event.dest_path)), is_existing=False)

    def _wait_until_ready(self, file_path: Path, timeout: int = 30) -> bool:
        """Waits until file size stabilizes and the OS releases write locks."""
        last_size = -1
        for _ in range(timeout * 2):
            if not file_path.exists():
                return False
            try:
                current_size = file_path.stat().st_size
                if current_size == last_size and current_size > 0:
                    with file_path.open("rb"):
                        return True
                last_size = current_size
            except (OSError, PermissionError):
                pass
            time.sleep(0.5)
        return False

    def _determine_category(self, file_path: Path) -> str:
        """Categorizes a file by keyword (filename/content) first, then extension."""
        name_lower = file_path.name.lower()
        ext_lower = file_path.suffix.lower()

        # 1. Check filename for keywords
        for category, keywords in KEYWORD_MAP.items():
            if any(kw in name_lower for kw in keywords):
                return category

        # 2. Check file content for keywords if plain text
        if ext_lower in TEXT_READABLE_EXTS:
            try:
                content_sample = file_path.read_text(encoding="utf-8", errors="ignore")[:4096].lower()
                for category, keywords in KEYWORD_MAP.items():
                    if any(kw in content_sample for kw in keywords):
                        return category
            except Exception as e:
                logging.debug(f"Could not read {file_path.name}: {e}")

        # 3. Fallback to extension matching
        for category, extensions in EXTENSION_MAP.items():
            if ext_lower in extensions:
                return category

        return "Misc"

    def _get_unique_destination(self, dest_dir: Path, original_path: Path) -> Path:
        """Builds a destination path using the file's original modified timestamp."""
        stem = original_path.stem
        suffix = original_path.suffix

        # Keep existing timestamp if already prefixed; otherwise use file's mtime
        if TIMESTAMP_PREFIX_RE.match(stem):
            base_name = stem
        else:
            mtime = original_path.stat().st_mtime
            timestamp = datetime.fromtimestamp(mtime).strftime("%Y%m%d_%H%M%S")
            base_name = f"{timestamp}_{stem}"

        dest_path = dest_dir / f"{base_name}{suffix}"

        # Prevent overwriting if an identical filename already exists
        counter = 1
        while dest_path.exists():
            dest_path = dest_dir / f"{base_name}_{counter}{suffix}"
            counter += 1

        return dest_path

    def _process_file(self, file_path: Path, is_existing: bool = False):
        # Ignore hidden/system files, active browser downloads, and files in subfolders
        if (
            file_path.name.startswith(".")
            or file_path.suffix.lower() in TEMP_EXTS
            or file_path.parent != WATCH_DIR
        ):
            return

        # For brand-new incoming files, wait for download/copy to finish writing
        if not is_existing and not self._wait_until_ready(file_path):
            logging.warning(f"Skipped {file_path.name} (vanished or still locked).")
            return

        if not file_path.exists():
            return

        category = self._determine_category(file_path)
        target_dir = WATCH_DIR / category
        target_dir.mkdir(parents=True, exist_ok=True)

        dest_path = self._get_unique_destination(target_dir, file_path)

        try:
            shutil.move(str(file_path), str(dest_path))
            logging.info(f"Moved: '{file_path.name}' -> '{category}/{dest_path.name}'")
        except Exception as e:
            logging.error(f"Failed to move {file_path.name}: {e}")


def organize_existing_files(handler: DownloadOrganizerHandler, path: Path):
    """Organizes files already sitting in the target directory at startup."""
    logging.info(f"Organizing existing files in '{path}'...")
    moved_count = 0
    for item in path.iterdir():
        if item.is_file():
            handler._process_file(item, is_existing=True)
            moved_count += 1
    logging.info(f"Startup sweep finished ({moved_count} files checked).")


def start_monitoring(path: Path):
    if not path.exists():
        logging.error(f"Directory does not exist: {path}")
        return

    event_handler = DownloadOrganizerHandler()

    # Step 1: Clean up already-downloaded files first
    organize_existing_files(event_handler, path)

    # Step 2: Watch for new downloads in real time
    observer = Observer()
    observer.schedule(event_handler, str(path), recursive=False)
    observer.start()

    logging.info(f"Monitoring '{path}' in real time. Press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        logging.info("Stopping monitor...")
    observer.join()


if __name__ == "__main__":
    start_monitoring(WATCH_DIR)