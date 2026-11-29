# EmuHub

A personal emulator frontend and ROM manager for Windows.  
Browse, download, extract, and launch games — all from one dark-themed GUI.

---

## Features

- **Library** — grid view of all your ROMs, auto-scanned from configured folders
  - Search bar with live filtering
  - Console filter pills — only shown for systems that have games (no clutter)
  - S / M / L card size toggle (persists across sessions)
  - Full game titles with region and disc info (e.g. `Resident Evil Code Veronica X (Europe · Disc 1)`)
- **Cover art** — generated title placeholders immediately; real box art loaded in background from local files or [SteamGridDB](https://www.steamgriddb.com/) (optional free API key)
- **Built-in browser** — romsfun.com loaded in an embedded Chromium view; click Download and the app handles the rest
- **Auto-extraction** — downloaded `.zip` / `.7z` / `.rar` archives are detected, console-identified, extracted to the right emulator folder, and the archive is deleted
- **Console detection** — multi-strategy pipeline: filename keywords → unambiguous extensions → filenames inside archive → `SYSTEM.CNF` (PS1 vs PS2) → ISO magic bytes (GameCube / Wii) → manual picker dialog
- **Downloads tab** — progress cards for every active download/extraction; manual import via file dialog
- **Settings** — emulator paths, SteamGridDB API key

---

## Supported Consoles

| ID | Console | Emulator |
|----|---------|----------|
| GB | Game Boy / Game Boy Color | mGBA |
| GBA | Game Boy Advance | mGBA |
| NDS | Nintendo DS | melonDS |
| 3DS | Nintendo 3DS | Lime3DS / Citra |
| NES | Nintendo (NES) | Mesen |
| SNES | Super Nintendo | Snes9x |
| N64 | Nintendo 64 | Gopher64 |
| GCN | GameCube | Dolphin |
| WII | Nintendo Wii | Dolphin |
| WIIU | Wii U | Cemu |
| NSW | Nintendo Switch | Ryujinx |
| PS1 | PlayStation | DuckStation |
| PS2 | PlayStation 2 | PCSX2 |
| PS3 | PlayStation 3 | RPCS3 |
| PSP | PlayStation Portable | PPSSPP |
| VITA | PlayStation Vita | Vita3K |
| GEN | Sega Genesis / Mega Drive | Fusion |
| SAT | Sega Saturn | Mednafen |
| DC | Dreamcast | Flycast |
| XBOX | Xbox | xemu |
| X360 | Xbox 360 | Xenia |

Console filter pills only appear for systems that have games — no clutter from consoles you haven't set up.

---

## Requirements

- Windows 10/11
- [Anaconda](https://www.anaconda.com/) Python 3.x (or any Python 3.9+ install)
- Conda packages: `pyqt`, `pyqtwebengine`, `py7zr`, `requests`

Install dependencies (first run only):

```
D:\emulators\EmuHub\install.bat
```

---

## Running

Double-click **`EmuHub.bat`** (launches windowless) or run directly:

```
python D:\emulators\EmuHub\main.py
```

---

## Directory Layout

```
D:\emulators\
├── EmuHub\
│   ├── main.py          ← entire application (single file)
│   ├── EmuHub.bat       ← launcher (windowless)
│   ├── install.bat      ← dependency checker / first-run installer
│   ├── settings.json    ← persisted user settings (card size, SGDB key)
│   ├── cache\covers\    ← downloaded cover art cache
│   └── downloads\       ← staging area for browser downloads
├── GBA\                 ← mGBA + GBA roms
├── DuckStation\         ← DuckStation + PS1 roms
├── PCSX2\               ← PCSX2 + PS2 roms
├── RPCS3\               ← RPCS3 + PS3 roms
├── Dolphin\
│   └── Iso\
│       ├── GC\          ← GameCube isos
│       └── ...
└── roms\                ← additional rom folders
```

---

## Cover Art (SteamGridDB)

1. Create a free account at [steamgriddb.com](https://www.steamgriddb.com/)
2. Go to **Account → Preferences → API Keys** and generate a key
3. Paste it in EmuHub **Settings → Cover Art**

Covers are cached locally after the first fetch.

---

## Author

[Lioss10](https://github.com/Lioss10)
