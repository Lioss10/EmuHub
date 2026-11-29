#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
EmuHub - Emulator Frontend & ROM Manager
Browse romsfun.com in the built-in browser; downloads are auto-extracted
and sorted into the right emulator folder, then appear in your library.
"""

import sys, os, re, json, zipfile, shutil, subprocess, threading, time
from pathlib import Path
from typing import Optional, Dict, List

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────

# BASE is the emulators root — the parent of the folder this script lives in.
# If the tester puts EmuHub inside their emulators folder (e.g. C:\Emulators\EmuHub\)
# everything resolves automatically.  The env-var override lets power users point
# to a different root without editing the file.
BASE        = Path(os.environ.get("EMUHUB_BASE",
                   Path(__file__).resolve().parent.parent))
DL_DIR      = Path(__file__).resolve().parent / "downloads"
CACHE_DIR   = Path(__file__).resolve().parent / "cache"
CONFIG_FILE = Path(__file__).resolve().parent / "settings.json"
HOME_URL    = "https://romsfun.com"

CONSOLES = {
    # ── Nintendo handhelds ────────────────────────────────────────────────────
    "GB": {
        "label": "Game Boy",
        "exe":   BASE / "GBA" / "mGBA.exe",
        "dirs":  [BASE / "roms" / "GB", BASE / "GBA" / "Games"],
        "exts":  {".gb", ".gbc", ".dmg", ".sgb"},
        "color": "#4a4a4a",
        "badge": "#757575",
        "icon":  "GB",
    },
    "GBA": {
        "label": "Game Boy Advance",
        "exe":   BASE / "GBA" / "mGBA.exe",
        "dirs":  [BASE / "roms" / "GBA", BASE / "GBA" / "Games",
                  BASE / "Dolphin" / "Iso"],
        "exts":  {".gba", ".agb"},
        "color": "#6a0404",
        "badge": "#c0392b",
        "icon":  "GBA",
    },
    "NDS": {
        "label": "Nintendo DS",
        "exe":   BASE / "melonDS" / "melonDS.exe",
        "dirs":  [BASE / "melonDS" / "roms", BASE / "roms" / "NDS"],
        "exts":  {".nds", ".dsi", ".ids"},
        "color": "#8b2500",
        "badge": "#bf360c",
        "icon":  "NDS",
    },
    "3DS": {
        "label": "Nintendo 3DS",
        "exe":   BASE / "Lime3DS" / "lime3ds-room.exe",
        "dirs":  [BASE / "Lime3DS" / "roms", BASE / "Citra" / "roms",
                  BASE / "roms" / "3DS"],
        "exts":  {".3ds", ".cia", ".cxi", ".app", ".3dsx"},
        "color": "#880e4f",
        "badge": "#c2185b",
        "icon":  "3DS",
    },
    "PSP": {
        "label": "PlayStation Portable",
        "exe":   BASE / "PPSSPP" / "PPSSPPWindows64.exe",
        "dirs":  [BASE / "PPSSPP" / "PSP" / "GAME", BASE / "roms" / "PSP"],
        "exts":  {".iso", ".cso", ".pbp"},
        "color": "#004d7a",
        "badge": "#0277bd",
        "icon":  "PSP",
    },
    "VITA": {
        "label": "PlayStation Vita",
        "exe":   BASE / "Vita3K" / "Vita3K.exe",
        "dirs":  [BASE / "Vita3K" / "ux0" / "app", BASE / "roms" / "Vita"],
        "exts":  {".vpk", ".pkg"},
        "color": "#003087",
        "badge": "#0d47a1",
        "icon":  "VITA",
    },
    # ── Nintendo home consoles ────────────────────────────────────────────────
    "NES": {
        "label": "Nintendo (NES)",
        "exe":   BASE / "Mesen" / "Mesen.exe",
        "dirs":  [BASE / "Mesen" / "roms", BASE / "roms" / "NES"],
        "exts":  {".nes", ".fds", ".unf", ".unif"},
        "color": "#8b2500",
        "badge": "#d84315",
        "icon":  "NES",
    },
    "SNES": {
        "label": "Super Nintendo",
        "exe":   BASE / "Snes9x" / "snes9x-x64.exe",
        "dirs":  [BASE / "Snes9x" / "roms", BASE / "roms" / "SNES"],
        "exts":  {".sfc", ".smc", ".fig", ".bs", ".st"},
        "color": "#6a1b9a",
        "badge": "#8e24aa",
        "icon":  "SNES",
    },
    "N64": {
        "label": "Nintendo 64",
        "exe":   BASE / "Gopher64" / "gopher64-windows-x86_64.exe",
        "dirs":  [BASE / "roms" / "N64", BASE / "Gopher64" / "games"],
        "exts":  {".z64", ".n64", ".v64"},
        "color": "#1a4a1a",
        "badge": "#4caf50",
        "icon":  "N64",
    },
    "GCN": {
        "label": "GameCube",
        "exe":   BASE / "Dolphin" / "Dolphin.exe",
        "dirs":  [BASE / "roms" / "GC", BASE / "roms" / "ngc",
                  BASE / "Dolphin" / "Iso"],
        "exts":  {".iso", ".gcm", ".rvz", ".wbfs", ".gcz"},
        "color": "#3d006e",
        "badge": "#7e57c2",
        "icon":  "GCN",
    },
    "WII": {
        "label": "Nintendo Wii",
        "exe":   BASE / "Dolphin" / "Dolphin.exe",
        "dirs":  [BASE / "Dolphin" / "Iso"],
        "exts":  {".iso", ".wbfs", ".rvz", ".wad"},
        "color": "#3d006e",
        "badge": "#ab47bc",
        "icon":  "WII",
    },
    "WIIU": {
        "label": "Wii U",
        "exe":   BASE / "Cemu" / "Cemu.exe",
        "dirs":  [BASE / "Cemu" / "mlc01", BASE / "roms" / "WiiU"],
        "exts":  {".wud", ".wux", ".wua", ".iso", ".rpx"},
        "color": "#2662a9",
        "badge": "#1976d2",
        "icon":  "WIIU",
    },
    "NSW": {
        "label": "Nintendo Switch",
        "exe":   BASE / "Ryujinx" / "Ryujinx.exe",
        "dirs":  [BASE / "Ryujinx" / "games", BASE / "roms" / "Switch"],
        "exts":  {".nsp", ".xci", ".nca"},
        "color": "#e60012",
        "badge": "#f44336",
        "icon":  "NSW",
    },
    # ── PlayStation ───────────────────────────────────────────────────────────
    "PS1": {
        "label": "PlayStation",
        "exe":   BASE / "DuckStation" / "duckstation-qt-x64-ReleaseLTCG.exe",
        "dirs":  [BASE / "roms" / "PSX", BASE / "DuckStation" / "games"],
        "exts":  {".bin", ".cue", ".img", ".iso", ".chd"},
        "color": "#003870",
        "badge": "#2980b9",
        "icon":  "PS1",
    },
    "PS2": {
        "label": "PlayStation 2",
        "exe":   BASE / "PCSX2" / "pcsx2-qt.exe",
        "dirs":  [BASE / "roms" / "PS2", BASE / "PCSX2" / "games"],
        "exts":  {".iso", ".bin", ".img", ".chd"},
        "color": "#1a3a6e",
        "badge": "#1e88e5",
        "icon":  "PS2",
    },
    "PS3": {
        "label": "PlayStation 3",
        "exe":   BASE / "RPCS3" / "rpcs3.exe",
        "dirs":  [BASE / "RPCS3" / "games"],
        "exts":  {".pkg", ".psn"},
        "color": "#1a3a6e",
        "badge": "#0097a7",
        "icon":  "PS3",
    },
    # ── Sega ─────────────────────────────────────────────────────────────────
    "GEN": {
        "label": "Sega Genesis",
        "exe":   BASE / "Fusion" / "Fusion.exe",
        "dirs":  [BASE / "Fusion" / "roms", BASE / "roms" / "Genesis"],
        "exts":  {".md", ".smd", ".gen", ".bin", ".32x"},
        "color": "#1a237e",
        "badge": "#3949ab",
        "icon":  "GEN",
    },
    "SAT": {
        "label": "Sega Saturn",
        "exe":   BASE / "Mednafen" / "mednafen.exe",
        "dirs":  [BASE / "Mednafen" / "roms", BASE / "roms" / "Saturn"],
        "exts":  {".cue", ".iso", ".chd", ".mds", ".ccd"},
        "color": "#37474f",
        "badge": "#546e7a",
        "icon":  "SAT",
    },
    "DC": {
        "label": "Dreamcast",
        "exe":   BASE / "Flycast" / "flycast.exe",
        "dirs":  [BASE / "Flycast" / "roms", BASE / "roms" / "DC"],
        "exts":  {".gdi", ".cdi", ".chd", ".iso"},
        "color": "#b71c1c",
        "badge": "#ef5350",
        "icon":  "DC",
    },
    # ── Xbox ──────────────────────────────────────────────────────────────────
    "XBOX": {
        "label": "Xbox",
        "exe":   BASE / "xemu" / "xemu.exe",
        "dirs":  [BASE / "xemu" / "roms", BASE / "roms" / "Xbox"],
        "exts":  {".iso", ".xbe"},
        "color": "#1b5e20",
        "badge": "#2e7d32",
        "icon":  "XBOX",
    },
    "X360": {
        "label": "Xbox 360",
        "exe":   BASE / "Xenia" / "xenia.exe",
        "dirs":  [BASE / "Xenia" / "roms", BASE / "roms" / "X360"],
        "exts":  {".iso", ".xex"},
        "color": "#1b5e20",
        "badge": "#388e3c",
        "icon":  "X360",
    },
}

EXT_MAP: Dict[str, str] = {}
for _cid, _cfg in CONSOLES.items():
    for _ext in _cfg["exts"]:
        EXT_MAP.setdefault(_ext, _cid)

ARCHIVE_EXTS = {".zip", ".7z", ".rar"}

# Card size presets  (W, H, cover_h, title_font_px)
CARD_SIZES = {
    "S": {"W": 130, "cover_h":  85, "title_font": 9},
    "M": {"W": 165, "cover_h": 110, "title_font": 11},
    "L": {"W": 210, "cover_h": 145, "title_font": 12},
}

# ─────────────────────────────────────────────────────────────────────────────
# OPTIONAL IMPORTS
# ─────────────────────────────────────────────────────────────────────────────

from PyQt5.QtWidgets import *
from PyQt5.QtCore    import *
from PyQt5.QtGui     import *

try:
    from PyQt5.QtWebEngineWidgets import (
        QWebEngineView, QWebEngineDownloadItem, QWebEngineProfile,
        QWebEnginePage
    )
    HAS_WEB = True
except ImportError:
    HAS_WEB = False

try:
    import py7zr;  HAS_7Z  = True
except ImportError:
    HAS_7Z = False

try:
    import requests; HAS_REQ = True
except ImportError:
    HAS_REQ = False

# ─────────────────────────────────────────────────────────────────────────────
# SETTINGS
# ─────────────────────────────────────────────────────────────────────────────

_SETTINGS: Dict = {}

def load_settings():
    global _SETTINGS
    try:
        _SETTINGS = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        _SETTINGS = {}
    _SETTINGS.setdefault("sgdb_key", "")
    _SETTINGS.setdefault("card_size", "M")

def save_settings():
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(_SETTINGS, indent=2), encoding="utf-8")

# ─────────────────────────────────────────────────────────────────────────────
# STYLESHEET  (GitHub-dark palette)
# ─────────────────────────────────────────────────────────────────────────────

STYLE = """
* { font-family: "Segoe UI", Arial, sans-serif; color: #c9d1d9; }

QToolTip {
    background: #1c2128; color: #e6edf3;
    border: 1px solid #58a6ff; border-radius: 4px;
    padding: 5px 8px; font-size: 12px;
}

QMainWindow, QWidget { background: #0d1117; }

/* ── Sidebar ── */
QWidget#sidebar { background: #161b22; border-right: 1px solid #30363d; }

QLabel#logo {
    color: #58a6ff; font-size: 18px; font-weight: 700;
    padding: 20px 16px 8px 16px; background: transparent;
}
QPushButton#nav {
    background: transparent; color: #8b949e;
    border: none; border-left: 3px solid transparent;
    border-radius: 0; padding: 11px 16px;
    text-align: left; font-size: 14px;
}
QPushButton#nav:hover  { background: #21262d; color: #c9d1d9; }
QPushButton#nav[on="1"] {
    background: #21262d; color: #58a6ff;
    border-left: 3px solid #58a6ff;
}
QLabel#ver { color: #484f58; font-size: 11px; padding: 10px 16px;
             background: transparent; }

/* ── Shared ── */
QLabel#page_title {
    color: #e6edf3; font-size: 22px; font-weight: 700; background: transparent;
}
QLabel#page_sub { color: #8b949e; font-size: 13px; background: transparent; }

/* ── Filter pills ── */
QPushButton#pill {
    background: #21262d; color: #8b949e;
    border: 1px solid #30363d; border-radius: 20px;
    padding: 5px 14px; font-size: 12px; min-width: 60px;
}
QPushButton#pill:hover { background: #30363d; color: #c9d1d9; }
QPushButton#pill[on="1"] {
    background: #1f6feb; color: #fff; border-color: #1f6feb;
}

/* ── Game card ── */
QFrame#card {
    background: #161b22; border: 1px solid #30363d; border-radius: 10px;
}
QFrame#card:hover { border-color: #58a6ff; background: #1c2129; }

QPushButton#play {
    background: #238636; color: #fff;
    border: none; border-radius: 6px;
    padding: 5px 0; font-size: 11px; font-weight: 700;
}
QPushButton#play:hover { background: #2ea043; }

/* ── Browser toolbar ── */
QWidget#toolbar { background: #161b22; border-bottom: 1px solid #30363d; }
QLineEdit#addr {
    background: #21262d; color: #c9d1d9;
    border: 1px solid #30363d; border-radius: 6px;
    padding: 5px 12px; font-size: 13px;
}
QLineEdit#addr:focus { border-color: #58a6ff; }
QPushButton#tbtn {
    background: #21262d; color: #c9d1d9;
    border: 1px solid #30363d; border-radius: 6px;
    padding: 5px 10px; font-size: 14px; min-width: 32px;
}
QPushButton#tbtn:hover { background: #30363d; }

/* ── Download card ── */
QFrame#dlcard { background: #161b22; border: 1px solid #30363d; border-radius: 8px; }

QProgressBar {
    background: #21262d; border: none; border-radius: 3px; max-height: 5px;
    text-align: center; color: transparent;
}
QProgressBar::chunk { background: #238636; border-radius: 3px; }

/* ── Scroll ── */
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical {
    background: transparent; width: 8px; margin: 0; border: none;
}
QScrollBar::handle:vertical {
    background: #30363d; border-radius: 4px; min-height: 20px;
}
QScrollBar::handle:vertical:hover { background: #484f58; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
"""

# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────

_REGION_MAP = [
    (re.compile(r"\(USA?\)", re.I),    "USA"),
    (re.compile(r"\(US\)",   re.I),    "USA"),
    (re.compile(r"\(U\)"),             "USA"),
    (re.compile(r"\(Europe\)", re.I),  "Europe"),
    (re.compile(r"\(EUR\)",  re.I),    "Europe"),
    (re.compile(r"\(E\)"),             "Europe"),
    (re.compile(r"\(Japan\)", re.I),   "Japan"),
    (re.compile(r"\(JPN\)",  re.I),    "Japan"),
    (re.compile(r"\(J\)"),             "Japan"),
    (re.compile(r"\(World\)", re.I),   "World"),
    (re.compile(r"\(W\)"),             "World"),
    (re.compile(r"\(PAL\)",  re.I),    "PAL"),
    (re.compile(r"\(NTSC\)", re.I),    "NTSC"),
]

def clean_name(stem: str) -> str:
    # Remove numeric ID prefix e.g. "2753 - " or "0042. "
    stem = re.sub(r"^\d{3,}\s*[-–.]\s*", "", stem)

    extras: list = []

    # Extract region tag (first match wins)
    for pat, label in _REGION_MAP:
        if pat.search(stem):
            extras.append(label)
            break

    # Extract disc/CD number
    dm = re.search(r"\((?:Disc|Disk|CD|GD)\s*(\d+)(?:\s*of\s*\d+)?\)", stem, re.I)
    if dm:
        extras.append(f"Disc {dm.group(1)}")

    # Extract revision/version tag: (Rev 1), (Rev A), (v1.1), (Beta), (Proto)
    vm = re.search(
        r"\((Rev\.?\s*[A-Za-z0-9]+|v\d[\w.]*|Beta|Proto)\)", stem, re.I)
    if vm:
        extras.append(vm.group(1))

    # Strip all parenthesised/bracketed content (including language lists, flags)
    stem = re.sub(r"\(.*?\)|\[.*?\]", "", stem)

    # Clean up separating dashes and whitespace
    stem = re.sub(r"\s+-\s+", " ", stem)
    stem = re.sub(r"\s+", " ", stem.replace("_", " ")).strip()

    if extras:
        stem += f" ({' · '.join(extras)})"

    return stem

def primary_dir(cid: str) -> Path:
    for d in CONSOLES[cid]["dirs"]:
        if d.exists():
            return d
    p = CONSOLES[cid]["dirs"][0]
    p.mkdir(parents=True, exist_ok=True)
    return p

# ── Console detection ─────────────────────────────────────────────────────────

# Extensions that unambiguously belong to one console
_UNAMBIGUOUS: Dict[str, str] = {
    # Game Boy family
    ".gb": "GB", ".gbc": "GB", ".dmg": "GB", ".sgb": "GB",
    ".gba": "GBA", ".agb": "GBA",
    # Nintendo DS / 3DS
    ".nds": "NDS", ".dsi": "NDS",
    ".3ds": "3DS", ".cia": "3DS", ".cxi": "3DS", ".3dsx": "3DS",
    # Nintendo home
    ".nes": "NES", ".fds": "NES",
    ".sfc": "SNES", ".smc": "SNES", ".fig": "SNES",
    ".z64": "N64", ".n64": "N64", ".v64": "N64",
    ".gcm": "GCN", ".rvz": "GCN", ".gcz": "GCN",
    ".wad": "WII",
    ".wud": "WIIU", ".wux": "WIIU", ".wua": "WIIU", ".rpx": "WIIU",
    ".nsp": "NSW", ".xci": "NSW", ".nca": "NSW",
    # PlayStation
    ".cue": "PS1",
    ".pkg": "PS3", ".psn": "PS3",
    ".cso": "PSP",
    ".vpk": "VITA",
    # Sega
    ".smd": "GEN", ".gen": "GEN", ".32x": "GEN",
    ".mds": "SAT", ".ccd": "SAT",
    ".gdi": "DC", ".cdi": "DC",
    # Xbox
    ".xbe": "XBOX",
    ".xex": "X360",
}

# GameCube / Wii magic bytes at a fixed offset inside the ISO
_GCN_MAGIC = b"\xc2\x33\x9f\x3d"   # offset 0x1C
_WII_MAGIC  = b"\x5d\x1c\x9e\xa3"   # offset 0x1C (different value)

# Keyword patterns in filenames
_NAME_HINTS = [
    # More-specific patterns first to avoid false positives
    (re.compile(r"\bps3\b|playstation.?3", re.I),                     "PS3"),
    (re.compile(r"\bps2\b|playstation.?2", re.I),                     "PS2"),
    (re.compile(r"\bps1\b|psx\b|psone\b|playstation.?1", re.I),       "PS1"),
    (re.compile(r"\bpsp\b|playstation.?portable", re.I),              "PSP"),
    (re.compile(r"\bvita\b|ps.?vita\b|psvita\b", re.I),               "VITA"),
    (re.compile(r"\bwii.?u\b|wiiu\b", re.I),                          "WIIU"),
    (re.compile(r"\bwii\b", re.I),                                     "WII"),
    (re.compile(r"\bgamecube\b|game.?cube\b|\bngc\b|\bgcn\b", re.I),  "GCN"),
    (re.compile(r"\bn64\b|nintendo.?64", re.I),                        "N64"),
    (re.compile(r"\b3ds\b|nintendo.?3ds\b|2ds\b", re.I),              "3DS"),
    (re.compile(r"\bnds\b|nintendo.?ds\b|\bds\b", re.I),              "NDS"),
    (re.compile(r"\bgba\b|game.?boy.?advance", re.I),                  "GBA"),
    (re.compile(r"\bgbc\b|game.?boy.?colou?r", re.I),                  "GB"),
    (re.compile(r"\bgb\b|game.?boy", re.I),                            "GB"),
    (re.compile(r"\bswitch\b|nintendo.?switch", re.I),                 "NSW"),
    (re.compile(r"\bnes\b|famicom\b|nintendo.?entertainment", re.I),   "NES"),
    (re.compile(r"\bsnes\b|super.?nintendo|super.?famicom", re.I),     "SNES"),
    (re.compile(r"\bxbox.?360\b|x360\b", re.I),                       "X360"),
    (re.compile(r"\bxbox\b", re.I),                                    "XBOX"),
    (re.compile(r"\bdreamcast\b|\bdc\b", re.I),                        "DC"),
    (re.compile(r"\bsaturn\b|sega.?saturn", re.I),                     "SAT"),
    (re.compile(r"\bgenesis\b|mega.?drive\b|megadrive\b", re.I),       "GEN"),
]

def _hint_from_name(name: str) -> Optional[str]:
    for pat, cid in _NAME_HINTS:
        if pat.search(name):
            return cid
    return None

def _sniff_iso_bytes(data: bytes) -> Optional[str]:
    """Detect GCN / Wii from the first 32 bytes of an ISO."""
    if len(data) >= 0x20:
        magic = data[0x1C:0x20]
        if magic == _GCN_MAGIC:
            return "GCN"
        if magic == _WII_MAGIC:
            return "WII"
    return None

def _sniff_system_cnf(text: str) -> Optional[str]:
    """Read SYSTEM.CNF content; BOOT2 → PS2, BOOT → PS1."""
    if re.search(r"BOOT2\s*=", text, re.I):
        return "PS2"
    if re.search(r"BOOT\s*=", text, re.I):
        return "PS1"
    return None

def _read_zip_bytes(zf: zipfile.ZipFile, name: str, n: int = 4096) -> bytes:
    with zf.open(name) as f:
        return f.read(n)

def sniff_archive(path: Path) -> Optional[str]:
    """
    Detect console for a zip / 7z in this order:
      1. Keyword in the archive filename
      2. Unambiguous extension inside the archive (.cue → PS1, .z64 → N64, …)
      3. Keyword in filenames inside the archive
      4. SYSTEM.CNF content (BOOT2 → PS2, BOOT → PS1) — most reliable for PS discs
      5. ISO magic bytes (GCN / Wii header)
      6. Return None → caller will ask the user
    """
    # 1. Archive filename keyword
    c = _hint_from_name(path.stem)
    if c:
        return c

    # Collect contents
    names: List[str] = []
    is_zip = path.suffix.lower() == ".zip"
    is_7z  = path.suffix.lower() == ".7z" and HAS_7Z

    try:
        if is_zip:
            with zipfile.ZipFile(path) as z:
                names = z.namelist()
        elif is_7z:
            with py7zr.SevenZipFile(path) as z:
                names = z.getnames()
    except Exception:
        pass

    if not names:
        return None

    # 2. Unambiguous extension inside archive
    for n in names:
        c = _UNAMBIGUOUS.get(Path(n).suffix.lower())
        if c:
            return c

    # 3. Keyword in filenames inside archive
    for n in names:
        c = _hint_from_name(Path(n).stem)
        if c:
            return c

    # 4. SYSTEM.CNF (definitive PS1 vs PS2 marker)
    cnf_names = [n for n in names if Path(n).name.upper() == "SYSTEM.CNF"]
    if cnf_names:
        try:
            if is_zip:
                with zipfile.ZipFile(path) as z:
                    text = _read_zip_bytes(z, cnf_names[0]).decode("ascii", errors="ignore")
                    c = _sniff_system_cnf(text)
                    if c:
                        return c
            elif is_7z:
                with py7zr.SevenZipFile(path) as z:
                    data = z.read([cnf_names[0]])
                    text = data[cnf_names[0]].read().decode("ascii", errors="ignore")
                    c = _sniff_system_cnf(text)
                    if c:
                        return c
        except Exception:
            pass

    # 5. ISO magic bytes (GCN / Wii)
    iso_names = [n for n in names if Path(n).suffix.lower() == ".iso"]
    if iso_names:
        try:
            if is_zip:
                with zipfile.ZipFile(path) as z:
                    header = _read_zip_bytes(z, iso_names[0], 32)
                    c = _sniff_iso_bytes(header)
                    if c:
                        return c
        except Exception:
            pass

    # 6. Cannot determine → caller asks the user
    return None

def detect_loose_file(path: Path) -> Optional[str]:
    """Detect console for a bare ROM file (not inside an archive)."""
    ext = path.suffix.lower()

    # Unambiguous extension
    c = _UNAMBIGUOUS.get(ext)
    if c:
        return c

    # Keyword in filename
    c = _hint_from_name(path.stem)
    if c:
        return c

    # Try reading file content for ISO types
    if ext == ".iso":
        try:
            with open(path, "rb") as f:
                header = f.read(32)
            c = _sniff_iso_bytes(header)
            if c:
                return c
            # Try SYSTEM.CNF inside the ISO (ISO 9660 primary volume at sector 16)
            # Quick check: read the volume descriptor area
            with open(path, "rb") as f:
                f.seek(16 * 2048)
                vd = f.read(2048)
            # Look for SYSTEM.CNF path in the volume (crude but works for most discs)
            if b"SYSTEM.CNF" in vd or b"system.cnf" in vd:
                # Read a broader chunk and search for BOOT keyword
                with open(path, "rb") as f:
                    f.seek(16 * 2048)
                    chunk = f.read(16 * 2048).decode("ascii", errors="ignore")
                c = _sniff_system_cnf(chunk)
                if c:
                    return c
        except OSError:
            pass

    # Cannot determine → return None so caller asks
    return None

def scan_library() -> List[Dict]:
    games, seen = [], set()
    for cid, cfg in CONSOLES.items():
        for d in cfg["dirs"]:
            if not d.exists():
                continue
            for f in sorted(d.rglob("*")):
                if not f.is_file():
                    continue
                if f.suffix.lower() not in cfg["exts"]:
                    continue
                key = f.stem.lower()
                if key in seen:
                    continue
                seen.add(key)
                games.append({
                    "title":   clean_name(f.stem),
                    "path":    str(f),
                    "console": cid,
                    "size":    f.stat().st_size,
                })
    return games

# ── Cover art helpers ─────────────────────────────────────────────────────────

def find_local_cover(game: Dict) -> Optional[Path]:
    stem = Path(game["path"]).stem
    dirs_to_check = [
        Path(game["path"]).parent,
        Path(game["path"]).parent / "covers",
        CACHE_DIR / "covers",
    ]
    for d in dirs_to_check:
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            p = d / (stem + ext)
            if p.exists():
                return p
    return None

def generate_placeholder(game: Dict, w: int = 165, h: int = 110) -> "QPixmap":
    cfg = CONSOLES[game["console"]]
    pix = QPixmap(w, h)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    grad = QLinearGradient(0, 0, w, h)
    grad.setColorAt(0, QColor(cfg["color"]))
    grad.setColorAt(1, QColor("#0d1117"))
    painter.fillRect(0, 0, w, h, QBrush(grad))
    # Dim overlay so text pops
    painter.fillRect(0, 0, w, h, QColor(0, 0, 0, 60))
    painter.setPen(QColor(255, 255, 255, 220))
    font = QFont("Segoe UI", 9, QFont.Bold)
    painter.setFont(font)
    painter.drawText(QRect(8, 8, w - 16, h - 16),
                     Qt.AlignCenter | Qt.TextWordWrap, game["title"])
    # Console badge text at bottom-right
    painter.setPen(QColor(255, 255, 255, 100))
    small = QFont("Segoe UI", 7, QFont.Bold)
    painter.setFont(small)
    painter.drawText(QRect(0, h - 18, w - 6, 16),
                     Qt.AlignRight | Qt.AlignVCenter, cfg["icon"])
    painter.end()
    return pix


class CoverWorker(QThread):
    # Emits (game_path, image_file_path) — QPixmap is created on the main thread
    done = pyqtSignal(str, str)

    def __init__(self, game: Dict):
        super().__init__()
        self.game = game

    def run(self):
        # 1. Try cached cover first (fastest)
        cache_path = CACHE_DIR / "covers" / f"{Path(self.game['path']).stem}.jpg"
        if cache_path.exists():
            self.done.emit(self.game["path"], str(cache_path))
            return

        # 2. Try a local cover image next to the ROM
        local = find_local_cover(self.game)
        if local:
            self.done.emit(self.game["path"], str(local))
            return

        # 3. Try SteamGridDB if an API key is configured
        key = _SETTINGS.get("sgdb_key", "").strip()
        if key and HAS_REQ:
            path = self._fetch_sgdb(key)
            if path:
                self.done.emit(self.game["path"], path)
                return

    def _fetch_sgdb(self, key: str) -> Optional[str]:
        try:
            hdrs = {"Authorization": f"Bearer {key}"}
            name = self.game["title"]
            r = requests.get(
                f"https://www.steamgriddb.com/api/v2/search/autocomplete/{name}",
                headers=hdrs, timeout=5)
            data = r.json()
            if not data.get("success") or not data["data"]:
                return None
            game_id = data["data"][0]["id"]
            r2 = requests.get(
                f"https://www.steamgriddb.com/api/v2/grids/game/{game_id}"
                "?dimensions=600x900&limit=1",
                headers=hdrs, timeout=5)
            data2 = r2.json()
            if not data2.get("success") or not data2["data"]:
                return None
            img_url = data2["data"][0]["url"]
            raw = requests.get(img_url, timeout=10).content
            cache_path = CACHE_DIR / "covers" / f"{Path(self.game['path']).stem}.jpg"
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            cache_path.write_bytes(raw)
            return str(cache_path)
        except Exception:
            return None


def launch(game: Dict):
    cfg = CONSOLES.get(game["console"])
    if not cfg:
        return
    exe = cfg["exe"]
    if not exe.exists():
        QMessageBox.warning(None, "Emulator not found",
                            f"Could not find:\n{exe}\n\nCheck Settings.")
        return
    subprocess.Popen([str(exe), game["path"]])

def do_extract(archive: Path, dest: Path, cb=None) -> List[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    out = []
    if archive.suffix.lower() == ".zip":
        with zipfile.ZipFile(archive) as z:
            names = z.namelist()
            for i, n in enumerate(names):
                z.extract(n, dest)
                out.append(dest / n)
                if cb:
                    cb(int((i + 1) / len(names) * 100))
    elif archive.suffix.lower() == ".7z" and HAS_7Z:
        with py7zr.SevenZipFile(archive) as z:
            names = z.getnames()
            z.extractall(dest)
            out = [dest / n for n in names]
        if cb:
            cb(100)
    return out

# ─────────────────────────────────────────────────────────────────────────────
# WORKERS
# ─────────────────────────────────────────────────────────────────────────────

class ScanWorker(QThread):
    done = pyqtSignal(list)
    def run(self):
        self.done.emit(scan_library())

class ExtractWorker(QThread):
    progress = pyqtSignal(int)
    done     = pyqtSignal(str, bool, str)

    def __init__(self, src: Path, dst: Path):
        super().__init__()
        self.src, self.dst = src, dst

    def run(self):
        try:
            files = do_extract(self.src, self.dst, self.progress.emit)
            self.done.emit(self.src.name, True, f"Extracted {len(files)} file(s)")
        except Exception as e:
            self.done.emit(self.src.name, False, str(e))

# ─────────────────────────────────────────────────────────────────────────────
# GAME CARD
# ─────────────────────────────────────────────────────────────────────────────

class GameCard(QFrame):
    play_clicked = pyqtSignal(dict)

    def __init__(self, game: Dict, size: str = "M", parent=None):
        super().__init__(parent)
        self.game = game
        sz = CARD_SIZES.get(size, CARD_SIZES["M"])
        self.W          = sz["W"]
        self.cover_h    = sz["cover_h"]
        self.title_font = sz["title_font"]
        self.setObjectName("card")
        self.setFixedWidth(self.W)
        self.setCursor(Qt.PointingHandCursor)
        self._build()

    def _build(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 8)
        v.setSpacing(4)

        cfg = CONSOLES[self.game["console"]]

        # Cover image \u2014 placeholder rendered immediately; replaced when real art loads
        cover = QLabel()
        cover.setFixedSize(self.W, self.cover_h)
        cover.setAlignment(Qt.AlignCenter)
        cover.setStyleSheet("border-radius: 10px 10px 0 0; background: transparent;")
        cover.setScaledContents(False)
        pix = generate_placeholder(self.game, self.W, self.cover_h)
        cover.setPixmap(pix)
        v.addWidget(cover)
        self._cover = cover

        # Kick off background cover loading
        self._cover_worker = CoverWorker(self.game)
        self._cover_worker.done.connect(self._on_cover)
        self._cover_worker.start()

        # Console badge
        badge = QLabel(cfg["label"])
        badge.setStyleSheet(
            f"background:{cfg['badge']};color:#fff;border-radius:3px;"
            "padding:1px 5px;font-size:9px;font-weight:700;")
        badge.setMaximumWidth(self.W - 16)
        bl = QHBoxLayout()
        bl.setContentsMargins(8, 0, 8, 0)
        bl.addWidget(badge)
        bl.addStretch()
        v.addLayout(bl)

        # Title \u2014 full name, word-wrapped
        t = self.game["title"]
        tl = QLabel(t)
        tl.setWordWrap(True)
        tl.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        tl.setStyleSheet(
            f"color:#e6edf3;font-size:{self.title_font}px;font-weight:600;"
            "padding:2px 8px 0 8px;background:transparent;")
        v.addWidget(tl)

        # Play button
        pb = QPushButton("\u25b6  Play")
        pb.setObjectName("play")
        pb.setFixedHeight(26)
        pb.clicked.connect(lambda: self.play_clicked.emit(self.game))
        pl = QHBoxLayout()
        pl.setContentsMargins(8, 0, 8, 0)
        pl.addWidget(pb)
        v.addLayout(pl)

    def _on_cover(self, game_path: str, img_path: str):
        # QPixmap is created here on the main thread (safe)
        if game_path != self.game["path"]:
            return
        pix = QPixmap(img_path)
        if not pix.isNull():
            self.set_cover(pix)

    def set_cover(self, pix: QPixmap):
        if pix.isNull():
            return
        scaled = pix.scaled(self.W, self.cover_h, Qt.KeepAspectRatio,
                            Qt.SmoothTransformation)
        if not scaled.isNull():
            self._cover.setPixmap(scaled)

# ─────────────────────────────────────────────────────────────────────────────
# LIBRARY PAGE
# ─────────────────────────────────────────────────────────────────────────────

class LibraryPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._games: List[Dict] = []
        self._filter = "ALL"
        self._search = ""
        self._cards:  List[GameCard] = []
        self._resize_timer = QTimer()
        self._resize_timer.setSingleShot(True)
        self._resize_timer.timeout.connect(self._relayout)
        self._search_timer = QTimer()
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self._rebuild_cards)
        self._build()

    def _build(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(14)

        h = QHBoxLayout()
        t = QLabel("My Library"); t.setObjectName("page_title")
        h.addWidget(t); h.addStretch()

        # Card size buttons
        self._size_btns: Dict[str, QPushButton] = {}
        cur = _SETTINGS.get("card_size", "M")
        for lbl in ("S", "M", "L"):
            sb = QPushButton(lbl); sb.setObjectName("pill")
            sb.setFixedWidth(32)
            sb.setProperty("on", "1" if lbl == cur else "0")
            sb.clicked.connect(lambda _, s=lbl: self._set_size(s))
            self._size_btns[lbl] = sb
            h.addWidget(sb)

        rb = QPushButton("\u27f3  Refresh"); rb.setObjectName("tbtn")
        rb.clicked.connect(self.scan)
        h.addWidget(rb)
        v.addLayout(h)

        # Search bar
        self._search_box = QLineEdit()
        self._search_box.setObjectName("addr")
        self._search_box.setPlaceholderText("\U0001f50d  Search games…")
        self._search_box.setClearButtonEnabled(True)
        self._search_box.textChanged.connect(self._on_search_changed)
        v.addWidget(self._search_box)

        self._prow = QHBoxLayout(); self._prow.setSpacing(8)
        self._pills: Dict[str, QPushButton] = {}
        self._prow.addStretch()
        v.addLayout(self._prow)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._container = QWidget()
        self._container.setStyleSheet("background:transparent;")
        self._grid = QGridLayout(self._container)
        self._grid.setSpacing(12)
        self._grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self._scroll.setWidget(self._container)
        v.addWidget(self._scroll)

        self._empty = QLabel(
            "No games found.\n\n"
            "Use the Browser tab to find and download games,\n"
            "or click \u2019Import File\u2019 in the Downloads tab.")
        self._empty.setAlignment(Qt.AlignCenter)
        self._empty.setStyleSheet(
            "color:#484f58;font-size:14px;padding:60px;background:transparent;")
        self._empty.hide()
        v.addWidget(self._empty)

        self.scan()

    def scan(self):
        self._worker = ScanWorker()
        self._worker.done.connect(self._on_scan)
        self._worker.start()

    def _on_scan(self, games: list):
        self._games = games
        self._rebuild_pills()
        self._rebuild_cards()

    def _rebuild_pills(self):
        # Clear existing pills (keep the trailing stretch)
        while self._prow.count():
            item = self._prow.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)
                w.deleteLater()
        self._pills = {}

        # Consoles that actually have games, in CONSOLES order
        order = list(CONSOLES.keys())
        active_consoles = sorted(
            {g["console"] for g in self._games if g["console"] in CONSOLES},
            key=lambda c: order.index(c)
        )

        if self._filter not in ("ALL",) and self._filter not in active_consoles:
            self._filter = "ALL"

        for cid in ["ALL"] + active_consoles:
            lbl = "All Games" if cid == "ALL" else CONSOLES[cid]["label"]
            btn = QPushButton(lbl); btn.setObjectName("pill")
            btn.setProperty("on", "1" if cid == self._filter else "0")
            btn.clicked.connect(lambda _, c=cid: self._set_filter(c))
            self._prow.addWidget(btn)
            self._pills[cid] = btn

        self._prow.addStretch()

    def _on_search_changed(self, text: str):
        self._search = text.strip().lower()
        self._search_timer.start(200)   # 200 ms debounce

    def _set_filter(self, cid: str):
        self._filter = cid
        for c, btn in self._pills.items():
            btn.setProperty("on", "1" if c == cid else "0")
            btn.style().unpolish(btn); btn.style().polish(btn)
        self._rebuild_cards()

    def _set_size(self, size: str):
        _SETTINGS["card_size"] = size
        save_settings()
        for lbl, btn in self._size_btns.items():
            btn.setProperty("on", "1" if lbl == size else "0")
            btn.style().unpolish(btn); btn.style().polish(btn)
        self._rebuild_cards()

    def _rebuild_cards(self):
        # Properly remove and delete existing card widgets before creating new ones
        for card in self._cards:
            card.setParent(None)
            card.deleteLater()
        while self._grid.count():
            self._grid.takeAt(0)

        size = _SETTINGS.get("card_size", "M")
        filtered = [
            g for g in self._games
            if (self._filter == "ALL" or g["console"] == self._filter)
            and (not self._search or self._search in g["title"].lower())
        ]
        self._cards = [GameCard(g, size=size) for g in filtered]
        for c in self._cards:
            c.play_clicked.connect(launch)
        self._relayout()
        if len(self._cards) == 0:
            if self._search:
                self._empty.setText(f'No games matching "{self._search}".')
            else:
                self._empty.setText(
                    "No games found.\n\n"
                    "Use the Browser tab to find and download games,\n"
                    "or click ’Import File’ in the Downloads tab.")
        self._empty.setVisible(len(self._cards) == 0)

    def _relayout(self):
        while self._grid.count():
            self._grid.takeAt(0)
        w = self._scroll.viewport().width()
        card_w = CARD_SIZES.get(_SETTINGS.get("card_size", "M"), CARD_SIZES["M"])["W"]
        cols = max(1, (w - 12) // (card_w + 12))
        for i, card in enumerate(self._cards):
            self._grid.addWidget(card, i // cols, i % cols)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._resize_timer.start(80)

# ─────────────────────────────────────────────────────────────────────────────
# BROWSER PAGE
# ─────────────────────────────────────────────────────────────────────────────

class _EmuPage(QWebEnginePage):
    """Custom page: re-routes popup/new-window requests back into the main
    view. Many ROM sites open their countdown or file link in a popup."""
    popup_url = pyqtSignal(str)

    def createWindow(self, win_type):
        tmp = QWebEnginePage(self.profile(), self)
        tmp.urlChanged.connect(lambda u, p=tmp: self._reroute(u, p))
        return tmp

    def _reroute(self, url, tmp_page):
        u = url.toString()
        if u and u not in ("about:blank", ""):
            self.popup_url.emit(u)
        tmp_page.deleteLater()


class BrowserPage(QWidget):
    def __init__(self, dl_page, parent=None):
        super().__init__(parent)
        self._dl      = dl_page
        self._pending: list = []
        self._build()

    def _build(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)

        # \u2500\u2500 Toolbar \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
        tb = QWidget(); tb.setObjectName("toolbar"); tb.setFixedHeight(50)
        h = QHBoxLayout(tb)
        h.setContentsMargins(12, 8, 12, 8); h.setSpacing(6)
        self._back   = QPushButton("\u2190"); self._back.setObjectName("tbtn");   self._back.setFixedSize(34, 32)
        self._fwd    = QPushButton("\u2192"); self._fwd.setObjectName("tbtn");    self._fwd.setFixedSize(34, 32)
        self._reload = QPushButton("\u27f3"); self._reload.setObjectName("tbtn"); self._reload.setFixedSize(34, 32)
        self._addr   = QLineEdit(HOME_URL);  self._addr.setObjectName("addr")
        self._addr.returnPressed.connect(self._nav)
        self._home   = QPushButton("\U0001f3e0"); self._home.setObjectName("tbtn"); self._home.setFixedSize(34, 32)
        self._home.clicked.connect(lambda: self._go(HOME_URL))
        for w in (self._back, self._fwd, self._reload):
            h.addWidget(w)
        h.addWidget(self._addr)
        h.addWidget(self._home)
        v.addWidget(tb)

        if HAS_WEB:
            # Named profile so its download signal is isolated
            self._profile = QWebEngineProfile("EmuHub", self)
            self._profile.downloadRequested.connect(self._on_dl)

            self._page = _EmuPage(self._profile, self)
            self._page.popup_url.connect(self._go)   # popups land here

            self._web = QWebEngineView()
            self._web.setPage(self._page)
            self._back.clicked.connect(self._web.back)
            self._fwd.clicked.connect(self._web.forward)
            self._reload.clicked.connect(self._web.reload)
            self._web.urlChanged.connect(
                lambda u: self._addr.setText(u.toString()))
            self._web.load(QUrl(HOME_URL))
            v.addWidget(self._web)

            # \u2500\u2500 Download status strip (hidden until a download starts) \u2500\u2500\u2500\u2500
            self._strip = QWidget()
            self._strip.setStyleSheet(
                "background:#0d2818;border-top:1px solid #238636;")
            self._strip.setFixedHeight(32)
            self._strip.hide()
            sh = QHBoxLayout(self._strip)
            sh.setContentsMargins(12, 4, 12, 4); sh.setSpacing(10)
            self._strip_lbl  = QLabel("\u2b07  Waiting\u2026")
            self._strip_lbl.setStyleSheet(
                "color:#3fb950;font-size:12px;background:transparent;")
            self._strip_bar  = QProgressBar()
            self._strip_bar.setFixedWidth(160); self._strip_bar.setValue(0)
            sh.addWidget(self._strip_lbl)
            sh.addWidget(self._strip_bar)
            sh.addStretch()
            v.addWidget(self._strip)

        else:
            self._back.setEnabled(False)
            self._fwd.setEnabled(False)
            self._reload.setEnabled(False)
            msg = QLabel(
                "\u26a0\ufe0f  Embedded browser not available.\n\n"
                "Install:  pip install PyQtWebEngine\n"
                "Then restart EmuHub.")
            msg.setAlignment(Qt.AlignCenter)
            msg.setStyleSheet(
                "color:#8b949e;font-size:14px;padding:60px;background:transparent;")
            v.addWidget(msg)

    def _nav(self):
        u = self._addr.text().strip()
        if not u.startswith("http"):
            u = "https://" + u
        self._go(u)

    def _go(self, url: str):
        self._addr.setText(url)
        if HAS_WEB:
            self._web.load(QUrl(url))

    # \u2500\u2500 Download interception \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500

    def _on_dl(self, dl):
        DL_DIR.mkdir(parents=True, exist_ok=True)

        # FIX 1: setPath() needs the FULL path including filename.
        # dl.path() already contains a suggested full path; keep the filename.
        suggested = Path(dl.path())
        fname     = suggested.name or "download"
        dest      = DL_DIR / fname
        # Avoid overwriting a previous file with the same name
        stem, sfx, n = dest.stem, dest.suffix, 1
        while dest.exists():
            dest = DL_DIR / f"{stem}_{n}{sfx}"; n += 1
        dl.setPath(str(dest))

        # FIX 2: wire signals BEFORE accept() so we never miss state changes
        self._pending.append(dl)
        dl.downloadProgress.connect(lambda recv, tot, d=dl:
                                     self._dl_progress(d, recv, tot))
        dl.stateChanged.connect(lambda s, d=dl: self._dl_state(d, s))
        dl.accept()

        # Show the strip
        self._strip_lbl.setText(f"\u2b07  {fname}")
        self._strip_lbl.setStyleSheet(
            "color:#3fb950;font-size:12px;background:transparent;")
        self._strip_bar.setValue(0)
        self._strip.show()

    def _dl_progress(self, dl, received: int, total: int):
        if total > 0:
            self._strip_bar.setValue(int(received / total * 100))
        mb = received / 1048576
        fname = Path(dl.path()).name
        self._strip_lbl.setText(f"\u2b07  {fname}  ({mb:.1f} MB)")

    def _dl_state(self, dl, state):
        if state == QWebEngineDownloadItem.DownloadCompleted:
            self._strip.hide()
            self._dl.enqueue(Path(dl.path()))
            if dl in self._pending:
                self._pending.remove(dl)
        elif state == QWebEngineDownloadItem.DownloadInterrupted:
            self._strip_lbl.setText("\u26a0  Download interrupted \u2014 try again")
            self._strip_lbl.setStyleSheet(
                "color:#f85149;font-size:12px;background:transparent;")
        elif state == QWebEngineDownloadItem.DownloadCancelled:
            self._strip.hide()

# ─────────────────────────────────────────────────────────────────────────────
# DOWNLOAD CARD
# ─────────────────────────────────────────────────────────────────────────────

# ─────────────────────────────────────────────────────────────────────────────
# CONSOLE PICKER  (shown when auto-detection cannot decide)
# ─────────────────────────────────────────────────────────────────────────────

class ConsolePicker(QDialog):
    """Modal dialog asking the user which console an ambiguous file belongs to."""

    def __init__(self, filename: str, parent=None):
        super().__init__(parent)
        self.chosen: Optional[str] = None
        self.setWindowTitle("Which console?")
        self.setModal(True)
        self.setMinimumWidth(380)
        self.setStyleSheet("""
            QDialog  { background:#161b22; }
            QLabel   { color:#c9d1d9; background:transparent; }
            QPushButton {
                background:#21262d; color:#c9d1d9;
                border:1px solid #30363d; border-radius:6px;
                padding:8px 18px; font-size:13px; min-width:110px;
            }
            QPushButton:hover { background:#30363d; }
        """)

        v = QVBoxLayout(self)
        v.setSpacing(14); v.setContentsMargins(20, 18, 20, 18)

        title = QLabel("Cannot auto-detect console")
        title.setStyleSheet("color:#e6edf3;font-size:15px;font-weight:700;")
        v.addWidget(title)

        info = QLabel(f"<b>{filename}</b><br>"
                      "Please choose which system this game is for:")
        info.setWordWrap(True)
        info.setStyleSheet("color:#8b949e;font-size:12px;")
        v.addWidget(info)

        # Grid of all supported consoles
        grid = QGridLayout(); grid.setSpacing(8)
        for i, (cid, cfg) in enumerate(CONSOLES.items()):
            btn = QPushButton(cfg["label"])
            btn.clicked.connect(lambda _, c=cid: self._pick(c))
            grid.addWidget(btn, i // 3, i % 3)
        v.addLayout(grid)

        cancel = QPushButton("Skip this file")
        cancel.setStyleSheet("color:#8b949e;border-color:#21262d;")
        cancel.clicked.connect(self.reject)
        v.addWidget(cancel, alignment=Qt.AlignRight)

    def _pick(self, cid: str):
        self.chosen = cid
        self.accept()


class DLCard(QFrame):
    def __init__(self, path: Path, parent=None):
        super().__init__(parent)
        self.path = path
        self.setObjectName("dlcard")
        self.setFixedHeight(90)
        v = QVBoxLayout(self)
        v.setContentsMargins(14, 10, 14, 10); v.setSpacing(5)

        r1 = QHBoxLayout()
        self._name = QLabel(path.name)
        self._name.setStyleSheet(
            "color:#e6edf3;font-size:13px;font-weight:600;background:transparent;")
        r1.addWidget(self._name); r1.addStretch()
        self._status = QLabel("Queued")
        self._status.setStyleSheet("color:#8b949e;font-size:12px;background:transparent;")
        r1.addWidget(self._status)
        v.addLayout(r1)

        self._bar = QProgressBar(); self._bar.setValue(0)
        v.addWidget(self._bar)

        r2 = QHBoxLayout()
        sz = path.stat().st_size / 1048576 if path.exists() else 0
        sl = QLabel(f"{sz:.1f} MB")
        sl.setStyleSheet("color:#484f58;font-size:11px;background:transparent;")
        r2.addWidget(sl); r2.addStretch()
        self._dest = QLabel("")
        self._dest.setStyleSheet("color:#484f58;font-size:11px;background:transparent;")
        r2.addWidget(self._dest)
        v.addLayout(r2)

    def set_status(self, text: str, color="#8b949e"):
        self._status.setText(text)
        self._status.setStyleSheet(
            f"color:{color};font-size:12px;background:transparent;")

    def set_progress(self, v: int): self._bar.setValue(v)
    def set_dest(self, t: str):     self._dest.setText(t)

# ─────────────────────────────────────────────────────────────────────────────
# DOWNLOADS PAGE
# ─────────────────────────────────────────────────────────────────────────────

class DownloadsPage(QWidget):
    _trigger = pyqtSignal(str)

    def __init__(self, library, parent=None):
        super().__init__(parent)
        self._library = library
        self._cards:   Dict[str, DLCard]        = {}
        self._workers: Dict[str, ExtractWorker] = {}
        self._trigger.connect(self._on_trigger)
        self._build()

    def _build(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20); v.setSpacing(14)

        h = QHBoxLayout()
        t = QLabel("Downloads"); t.setObjectName("page_title")
        h.addWidget(t); h.addStretch()
        ib = QPushButton("\U0001f4c2  Import File"); ib.setObjectName("tbtn")
        ib.clicked.connect(self._manual)
        h.addWidget(ib)
        v.addLayout(h)

        sub = QLabel(
            "Files downloaded via the Browser are automatically extracted "
            "and added to your library.")
        sub.setObjectName("page_sub")
        v.addWidget(sub)

        sc = QScrollArea(); sc.setWidgetResizable(True)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        ctr = QWidget(); ctr.setStyleSheet("background:transparent;")
        self._list = QVBoxLayout(ctr)
        self._list.setSpacing(8); self._list.setAlignment(Qt.AlignTop)
        sc.setWidget(ctr)
        v.addWidget(sc)

        self._empty = QLabel(
            "No downloads yet.\n\nUse the Browser tab to download games,\n"
            "or click \u2018Import File\u2019 to add an archive you already have.")
        self._empty.setAlignment(Qt.AlignCenter)
        self._empty.setStyleSheet(
            "color:#484f58;font-size:14px;padding:60px;background:transparent;")
        v.addWidget(self._empty)

    def enqueue(self, path: Path):
        self._trigger.emit(str(path))

    @pyqtSlot(str)
    def _on_trigger(self, path_str: str):
        self._process(Path(path_str))

    def _process(self, path: Path):
        if not path.exists():
            return
        self._empty.hide()
        card = DLCard(path)
        self._cards[str(path)] = card
        self._list.insertWidget(0, card)

        ext = path.suffix.lower()
        if ext in ARCHIVE_EXTS:
            console = sniff_archive(path)
            if not console:
                console = self._ask_console(path.name)
            if not console:
                card.set_status('⚠ Skipped — console unknown', '#f85149')
                return
            dest = primary_dir(console)
            card.set_status(f'Extracting → {CONSOLES[console]["label"]}', '#58a6ff')
            card.set_dest(str(dest))
            self._extract(path, dest, card, console)
        else:
            console = detect_loose_file(path)
            if not console:
                console = self._ask_console(path.name)
            if not console:
                card.set_status('⚠ Skipped — console unknown', '#f85149')
                return
            dest = primary_dir(console)
            card.set_status(f'Copying → {CONSOLES[console]["label"]}', '#58a6ff')
            card.set_dest(str(dest))
            self._copy(path, dest, card, console)

    def _ask_console(self, filename):
        dlg = ConsolePicker(filename, self)
        dlg.exec_()
        return dlg.chosen

    def _extract(self, src: Path, dst: Path, card: DLCard, console: str):
        w = ExtractWorker(src, dst)
        w.progress.connect(card.set_progress)
        def on_done(name, ok, msg, c=console, s=src):
            if ok:
                card.set_status("\u2713 Done \u2014 added to library", "#3fb950")
                card.set_progress(100)
                try:
                    s.unlink()
                except Exception:
                    pass
                self._library.scan()
            else:
                card.set_status(f"\u2717 {msg}", "#f85149")
        w.done.connect(on_done)
        self._workers[str(src)] = w
        w.start()

    def _copy(self, src: Path, dst: Path, card: DLCard, console: str):
        try:
            shutil.copy2(src, dst / src.name)
            card.set_status("\u2713 Done \u2014 added to library", "#3fb950")
            card.set_progress(100)
            self._library.scan()
        except Exception as e:
            card.set_status(f"\u2717 {e}", "#f85149")

    def _manual(self):
        all_exts = ["*.zip", "*.7z", "*.rar"] + [
            f"*{e}" for c in CONSOLES.values() for e in c["exts"]]
        path, _ = QFileDialog.getOpenFileName(
            self, "Import ROM or Archive",
            str(Path.home() / "Downloads"),
            "ROM / Archives (" + " ".join(sorted(set(all_exts))) + ")")
        if path:
            self._process(Path(path))

# ─────────────────────────────────────────────────────────────────────────────
# SETTINGS PAGE
# ─────────────────────────────────────────────────────────────────────────────

class SettingsPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build()

    def _section(self, text: str) -> QLabel:
        l = QLabel(text.upper())
        l.setStyleSheet(
            "color:#484f58;font-size:10px;font-weight:700;"
            "letter-spacing:1px;border-bottom:1px solid #21262d;"
            "padding-bottom:5px;margin-top:10px;background:transparent;")
        return l

    def _build(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20); v.setSpacing(10)

        t = QLabel("Settings"); t.setObjectName("page_title")
        v.addWidget(t)

        v.addWidget(self._section("Emulator Executables"))
        for cid, cfg in CONSOLES.items():
            row = QHBoxLayout()
            lbl = QLabel(f"{cfg['label']}:")
            lbl.setFixedWidth(150)
            lbl.setStyleSheet("color:#8b949e;font-size:13px;background:transparent;")
            inp = QLineEdit(str(cfg["exe"]))
            inp.setObjectName("addr"); inp.setReadOnly(True)
            exists = QLabel("\u2713" if cfg["exe"].exists() else "\u2717")
            exists.setStyleSheet(
                f"color:{'#3fb950' if cfg['exe'].exists() else '#f85149'};"
                "font-size:14px;font-weight:700;background:transparent;")
            exists.setFixedWidth(20)
            row.addWidget(lbl); row.addWidget(inp); row.addWidget(exists)
            v.addLayout(row)

        v.addWidget(self._section("Cover Art  —  SteamGridDB"))
        sgdb_info = QLabel(
            "Get a free API key at steamgriddb.com → Account → API Keys.\n"
            "EmuHub will auto-fetch cover art for all library games when set.")
        sgdb_info.setStyleSheet(
            "color:#484f58;font-size:11px;background:transparent;")
        v.addWidget(sgdb_info)
        sgdb_row = QHBoxLayout()
        sgdb_lbl = QLabel("API Key:")
        sgdb_lbl.setFixedWidth(80)
        sgdb_lbl.setStyleSheet("color:#8b949e;font-size:13px;background:transparent;")
        self._sgdb_inp = QLineEdit(_SETTINGS.get("sgdb_key", ""))
        self._sgdb_inp.setObjectName("addr")
        self._sgdb_inp.setPlaceholderText("Paste your SteamGridDB API key here…")
        self._sgdb_inp.setEchoMode(QLineEdit.Password)
        self._sgdb_inp.editingFinished.connect(self._save_sgdb_key)
        sgdb_save = QPushButton("Save")
        sgdb_save.setObjectName("tbtn")
        sgdb_save.clicked.connect(self._save_sgdb_key)
        sgdb_row.addWidget(sgdb_lbl)
        sgdb_row.addWidget(self._sgdb_inp)
        sgdb_row.addWidget(sgdb_save)
        v.addLayout(sgdb_row)

        v.addWidget(self._section("About"))
        ab = QLabel(
            f"EmuHub v1.0  |  Emulator Frontend & ROM Manager\n"
            f"Base folder: {BASE}\n"
            f"Browser: {'Available' if HAS_WEB else 'Install PyQtWebEngine'}\n"
            f"7z support: {'Available' if HAS_7Z  else 'Install py7zr'}")
        ab.setStyleSheet(
            "color:#484f58;font-size:12px;background:transparent;line-height:1.6;")
        v.addWidget(ab)
        v.addStretch()

    def _save_sgdb_key(self):
        key = self._sgdb_inp.text().strip()
        _SETTINGS["sgdb_key"] = key
        save_settings()

# ─────────────────────────────────────────────────────────────────────────────
# MAIN WINDOW
# ─────────────────────────────────────────────────────────────────────────────

PAGES = [
    ("\U0001f3ae  Library",   0),
    ("\U0001f310  Browser",   1),
    ("\u2b07  Downloads", 2),
    ("\u2699  Settings",  3),
]

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("EmuHub")
        self.resize(1300, 820)
        self.setMinimumSize(900, 600)
        self._build()
        self._nav(0)

    def _build(self):
        root = QWidget(); self.setCentralWidget(root)
        hl = QHBoxLayout(root)
        hl.setContentsMargins(0, 0, 0, 0); hl.setSpacing(0)

        # Sidebar
        sb = QWidget(); sb.setObjectName("sidebar"); sb.setFixedWidth(185)
        sv = QVBoxLayout(sb)
        sv.setContentsMargins(0, 0, 0, 0); sv.setSpacing(0)
        logo = QLabel("\u26a1 EmuHub"); logo.setObjectName("logo")
        sv.addWidget(logo)
        sv.addSpacing(4)

        self._nav_btns: List[QPushButton] = []
        for label, idx in PAGES:
            btn = QPushButton(f"   {label}"); btn.setObjectName("nav")
            btn.setProperty("on", "0"); btn.setFixedHeight(46)
            btn.clicked.connect(lambda _, i=idx: self._nav(i))
            sv.addWidget(btn); self._nav_btns.append(btn)

        sv.addStretch()
        ver = QLabel("v1.0"); ver.setObjectName("ver"); sv.addWidget(ver)
        hl.addWidget(sb)

        # Pages
        self._stack = QStackedWidget()
        self._lib      = LibraryPage()
        self._dl       = DownloadsPage(self._lib)
        self._browser  = BrowserPage(self._dl)
        self._settings = SettingsPage()
        self._stack.addWidget(self._lib)
        self._stack.addWidget(self._browser)
        self._stack.addWidget(self._dl)
        self._stack.addWidget(self._settings)
        hl.addWidget(self._stack)

    def _nav(self, idx: int):
        self._stack.setCurrentIndex(idx)
        for i, btn in enumerate(self._nav_btns):
            btn.setProperty("on", "1" if i == idx else "0")
            btn.style().unpolish(btn); btn.style().polish(btn)

# ─────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

def main():
    for d in (DL_DIR, CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)
    load_settings()

    if HAS_WEB:
        os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu")

    app = QApplication(sys.argv)
    app.setApplicationName("EmuHub")
    app.setStyleSheet(STYLE)

    p = QPalette()
    p.setColor(QPalette.Window,          QColor("#0d1117"))
    p.setColor(QPalette.WindowText,      QColor("#c9d1d9"))
    p.setColor(QPalette.Base,            QColor("#161b22"))
    p.setColor(QPalette.AlternateBase,   QColor("#21262d"))
    p.setColor(QPalette.Text,            QColor("#c9d1d9"))
    p.setColor(QPalette.Button,          QColor("#21262d"))
    p.setColor(QPalette.ButtonText,      QColor("#c9d1d9"))
    p.setColor(QPalette.Link,            QColor("#58a6ff"))
    p.setColor(QPalette.Highlight,       QColor("#1f6feb"))
    p.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    app.setPalette(p)

    win = MainWindow()
    win.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
