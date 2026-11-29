# EmuHub — Claude Code Context

## What this project is

A single-file PyQt5 desktop application (`main.py`) that acts as an emulator frontend and ROM manager for Windows. It has a built-in Chromium browser (PyQtWebEngine), a ROM library view, and an automatic download→extract→sort pipeline.

## Tech stack

- **Python 3.x via Anaconda** at `D:\Programs\anaconda3\python.exe`
- **PyQt5** (conda-installed `pyqt 5.15.x`) — NOT PyQt6 (DLL conflicts on this machine)
- **PyQtWebEngine** (conda-installed `pyqtwebengine 5.15.x`)
- **py7zr** — 7z extraction
- **requests** — HTTP (cover art, SteamGridDB)
- Launcher: `EmuHub.bat` calls `pythonw.exe main.py`

> PyQt6 was tried and failed on this machine due to DLL split between user site-packages and Anaconda. Always use PyQt5.

## File layout

```
D:\emulators\EmuHub\
├── main.py          ← entire app — edit this
├── CLAUDE.md        ← you are here
├── README.md
├── EmuHub.bat       ← windowless launcher
├── install.bat
├── settings.json    ← runtime settings (auto-generated)
├── cache\covers\    ← cached cover art (auto-generated)
└── downloads\       ← browser download staging (auto-generated)
```

## main.py structure (top → bottom)

| Section | What it does |
|---------|-------------|
| `CONFIGURATION` | `BASE`, `DL_DIR`, `CACHE_DIR`, `CONFIG_FILE`, `CONSOLES` dict, `CARD_SIZES`, `ARCHIVE_EXTS` |
| `OPTIONAL IMPORTS` | PyQt5 imports, `HAS_WEB`, `HAS_7Z`, `HAS_REQ` guards |
| `SETTINGS` | `_SETTINGS` dict, `load_settings()`, `save_settings()` |
| `STYLESHEET` | `STYLE` string — GitHub dark palette |
| `HELPERS` | `clean_name()`, `primary_dir()`, console detection pipeline, `scan_library()` |
| `Cover art helpers` | `find_local_cover()`, `generate_placeholder()`, `CoverWorker(QThread)` |
| `launch()` | Opens game in the right emulator via `subprocess.Popen` |
| `do_extract()` | zip/7z extraction to destination folder |
| `WORKERS` | `ScanWorker(QThread)`, `ExtractWorker(QThread)` |
| `GAME CARD` | `GameCard(QFrame)` — single card in the library grid |
| `LIBRARY PAGE` | `LibraryPage(QWidget)` — search, filter pills, S/M/L size, grid of GameCards |
| `BROWSER PAGE` | `_EmuPage`, `BrowserPage` — embedded Chromium, download interception |
| `DOWNLOADS PAGE` | `DownloadsPage` — DLCard list, extraction queue, ConsolePicker dialog |
| `SETTINGS PAGE` | `SettingsPage` — emulator paths, SteamGridDB API key |
| `MAIN WINDOW` | `MainWindow` — sidebar nav, stacked pages |
| `ENTRY POINT` | `main()` |

## Key design decisions

- **Single file** — keep everything in `main.py`. No modules, no packages.
- **QThread workers** — scan and extraction run off the main thread; always use `pyqtSignal` to send results back, never touch Qt widgets from a worker thread.
- **QPixmap must be created on the main thread** — `CoverWorker` emits a file path string; `GameCard._on_cover` creates the `QPixmap` in the slot (main thread).
- **Named QWebEngineProfile("EmuHub")** — isolates download signals from the default profile.
- **Popup download handling** — `_EmuPage(QWebEnginePage)` overrides `createWindow()` to catch popup-window downloads and reroute the URL to the main view.

## Console detection pipeline (`sniff_archive` / `detect_loose_file`)

1. Keywords in archive filename
2. Unambiguous extensions (`.gba`, `.gcm`, `.rvz`, `.z64`, etc.)
3. Keywords in filenames inside the archive
4. `SYSTEM.CNF` content (`BOOT2` → PS2, `BOOT` → PS1)
5. ISO magic bytes at offset `0x1C` (GameCube `\xc2\x33\x9f\x3d`, Wii `\x5d\x1c\x9e\xa3`)
6. `ConsolePicker` dialog — user manually picks

## ROM directories

Configured in `CONSOLES` dict. `scan_library()` uses `rglob("*")` so it descends into subdirs (e.g. `Dolphin/Iso/GC/`).

## Settings (settings.json)

| Key | Type | Description |
|-----|------|-------------|
| `card_size` | `"S"` / `"M"` / `"L"` | Library card size |
| `sgdb_key` | string | SteamGridDB API key for cover art |

## How to run / test

```powershell
# Check syntax
& "D:\Programs\anaconda3\python.exe" -c "import ast; ast.parse(open('main.py').read())"

# Run (with visible console for errors)
& "D:\Programs\anaconda3\python.exe" "D:\emulators\EmuHub\main.py"

# Run windowless (normal use)
.\EmuHub.bat
```

## Things to watch out for

- Do not switch to PyQt6 — it fails on this machine.
- Keep all Qt widget operations on the main thread.
- `generate_placeholder()` calls `QPainter` — only call it after `QApplication` exists (i.e. from widget constructors, not at module level).
- `fillRect` with a gradient requires `QBrush(grad)` — passing a raw `QLinearGradient` crashes.
- `CoverWorker` emits `(str, str)` — game path + image file path. The slot `_on_cover` creates the `QPixmap`.
