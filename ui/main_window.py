import sqlite3
from io import BytesIO
from pathlib import Path

import requests
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QPixmap, QColor, QFont
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QScrollArea, QGridLayout, QFrame, QProgressBar, QMessageBox,
    QListWidget, QListWidgetItem, QStackedWidget, QGraphicsDropShadowEffect
)

from core import cache
from core.downloader import Download
from core.launcher import launch
from core.paths import downloads_dir
from core.genres import GENRES

BG       = "#0b0b10"
PANEL    = "#13131a"
PANEL_2  = "#1a1a24"
CARD     = "#16161f"
CARD_HOV = "#1e1e2a"
ACCENT   = "#5b8cff"
ACCENT_2 = "#7c5cff"
TEXT     = "#e8e8f0"
TEXT_DIM = "#8a8aa0"
BORDER   = "#242430"


def fmt_size(n: int) -> str:
    if not n:
        return ""
    gb = n / (1024**3)
    if gb >= 1:
        return f"{gb:.1f} GB"
    mb = n / (1024**2)
    return f"{mb:.0f} MB"


class SyncThread(QThread):
    done = pyqtSignal(int)
    error = pyqtSignal(str)

    def run(self):
        try:
            from scrapers import fitgirl, steamrip
            fg = fitgirl.fetch_catalog(1, 20)
            sr = steamrip.fetch_catalog(1, max_detail=10)
            cache.upsert_games(fg + sr)
            self.done.emit(len(fg) + len(sr))
        except Exception as e:
            self.error.emit(str(e))


class CoverLoader:
    _cache = {}

    @classmethod
    def get(cls, url: str, w: int, h: int):
        if not url:
            return None
        key = f"{url}|{w}x{h}"
        if key in cls._cache:
            return cls._cache[key]
        try:
            r = requests.get(url, timeout=12, headers={"User-Agent": "Mozilla/5.0"})
            pix = QPixmap()
            pix.loadFromData(r.content)
            if pix.isNull():
                return None
            scaled = pix.scaled(
                w, h,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation
            )
            cls._cache[key] = scaled
            return scaled
        except Exception:
            return None


class GameCard(QFrame):
    def __init__(self, game: dict, on_install, on_play):
        super().__init__()
        self.game = game
        self.on_install = on_install
        self.on_play = on_play
        self.setObjectName("card")
        self.setFixedSize(280, 360)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.setStyleSheet(f"""
            QFrame#card {{
                background: {CARD};
                border-radius: 14px;
                border: 1px solid {BORDER};
            }}
            QFrame#card:hover {{
                background: {CARD_HOV};
                border: 1px solid {ACCENT};
            }}
        """)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 140))
        self.setGraphicsEffect(shadow)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self.cover = QLabel()
        self.cover.setFixedSize(280, 170)
        self.cover.setStyleSheet(
            f"background: {PANEL_2}; border-top-left-radius: 14px; "
            f"border-top-right-radius: 14px;"
        )
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self.cover)

        body = QWidget()
        body.setStyleSheet("background: transparent;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(14, 12, 14, 14)
        bl.setSpacing(8)
        lay.addWidget(body)

        title = QLabel(game["title"])
        title.setWordWrap(True)
        title.setStyleSheet(f"color: {TEXT}; font-size: 14px; font-weight: 700;")
        title.setMaximumHeight(42)
        bl.addWidget(title)

        meta = QHBoxLayout()
        meta.setSpacing(6)

        src_lbl = QLabel(game["source"].upper())
        src_color = ACCENT if game["source"] == "steamrip" else ACCENT_2
        src_lbl.setStyleSheet(f"""
            color: white;
            background: {src_color};
            padding: 2px 8px;
            border-radius: 6px;
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 1px;
        """)
        meta.addWidget(src_lbl)

        size_txt = fmt_size(game.get("size", 0))
        if size_txt:
            sz = QLabel(size_txt)
            sz.setStyleSheet(f"color: {TEXT_DIM}; font-size: 11px;")
            meta.addWidget(sz)

        meta.addStretch()
        bl.addLayout(meta)

        chips_row = QHBoxLayout()
        chips_row.setSpacing(4)
        for g in (game.get("genres") or [])[:2]:
            chip = QLabel(g)
            chip.setStyleSheet(f"""
                color: {ACCENT};
                background: rgba(91,140,255,0.12);
                padding: 2px 7px;
                border-radius: 5px;
                font-size: 9px;
                font-weight: 600;
            """)
            chips_row.addWidget(chip)
        chips_row.addStretch()
        bl.addLayout(chips_row)

        bl.addStretch()

        installed = any(i["id"] == game["id"] for i in cache.installed_list())
        self.btn = QPushButton("PLAY" if installed else "DOWNLOAD")
        self.btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn.setStyleSheet(f"""
            QPushButton {{
                background: {ACCENT};
                color: white;
                border: none;
                padding: 9px;
                border-radius: 8px;
                font-weight: 700;
                font-size: 12px;
                letter-spacing: 1px;
            }}
            QPushButton:hover {{ background: {ACCENT_2}; }}
        """)
        if installed:
            self.btn.clicked.connect(lambda: self.on_play(game))
        else:
            self.btn.clicked.connect(lambda: self.on_install(game))
        bl.addWidget(self.btn)

        QTimer.singleShot(30, self._load_cover)

    def _load_cover(self):
        pix = CoverLoader.get(self.game.get("cover", ""), 280, 170)
        if pix:
            self.cover.setPixmap(pix)


class GenreChip(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {TEXT_DIM};
                border: none;
                text-align: left;
                padding: 9px 14px;
                border-radius: 8px;
                font-size: 13px;
                font-weight: 500;
            }}
            QPushButton:hover {{ background: {PANEL_2}; color: {TEXT}; }}
            QPushButton:checked {{
                background: {ACCENT};
                color: white;
                font-weight: 700;
            }}
        """)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Repackr")
        self.resize(1400, 860)
        self.setMinimumSize(1100, 700)
        self.setStyleSheet(f"QMainWindow {{ background: {BG}; }}")
        self._current_genre = "All"
        self._current_query = ""
        self._cards = []
        self._build()

    def _build(self):
        root = QWidget()
        self.setCentralWidget(root)
        h = QHBoxLayout(root)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        side = QFrame()
        side.setFixedWidth(230)
        side.setStyleSheet(f"""
            QFrame {{
                background: {PANEL};
                border-right: 1px solid {BORDER};
            }}
        """)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(0)

        brand_box = QWidget()
        bl = QVBoxLayout(brand_box)
        bl.setContentsMargins(22, 22, 22, 16)
        bl.setSpacing(2)

        logo = QLabel("REPACKR")
        logo.setStyleSheet(
            f"color: {TEXT}; font-size: 22px; font-weight: 800; letter-spacing: 5px;"
        )
        bl.addWidget(logo)

        tag = QLabel("your ship, free")
        tag.setStyleSheet(
            f"color: {TEXT_DIM}; font-size: 10px; letter-spacing: 2px;"
        )
        bl.addWidget(tag)
        sl.addWidget(brand_box)

        nav_box = QWidget()
        nl = QVBoxLayout(nav_box)
        nl.setContentsMargins(14, 0, 14, 8)
        nl.setSpacing(4)
        self.nav_buttons = {}
        for key, label in [("dock", "Dock"), ("cargo", "Cargo")]:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {TEXT_DIM};
                    border: none;
                    text-align: left;
                    padding: 10px 14px;
                    border-radius: 8px;
                    font-size: 13px;
                    font-weight: 600;
                }}
                QPushButton:hover {{ background: {PANEL_2}; color: {TEXT}; }}
                QPushButton:checked {{ background: {PANEL_2}; color: {TEXT}; }}
            """)
            btn.clicked.connect(lambda _, k=key: self._switch_tab(k))
            nl.addWidget(btn)
            self.nav_buttons[key] = btn
        self.nav_buttons["dock"].setChecked(True)
        sl.addWidget(nav_box)

        div = QFrame()
        div.setFixedHeight(1)
        div.setStyleSheet(f"background: {BORDER};")
        sl.addWidget(div)

        glbl = QLabel("GENRES")
        glbl.setStyleSheet(f"""
            color: {TEXT_DIM};
            font-size: 10px;
            font-weight: 700;
            letter-spacing: 2px;
            padding: 14px 22px 6px 22px;
        """)
        sl.addWidget(glbl)

        g_scroll = QScrollArea()
        g_scroll.setWidgetResizable(True)
        g_scroll.setStyleSheet("border: none; background: transparent;")
        g_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        g_host = QWidget()
        g_host.setStyleSheet("background: transparent;")
        gl = QVBoxLayout(g_host)
        gl.setContentsMargins(14, 0, 14, 14)
        gl.setSpacing(2)

        self.genre_chips = {}
        all_chip = GenreChip("All")
        all_chip.setChecked(True)
        all_chip.clicked.connect(lambda: self._set_genre("All"))
        gl.addWidget(all_chip)
        self.genre_chips["All"] = all_chip

        for g in GENRES:
            chip = GenreChip(g)
            chip.clicked.connect(lambda _, gg=g: self._set_genre(gg))
            gl.addWidget(chip)
            self.genre_chips[g] = chip

        gl.addStretch()
        g_scroll.setWidget(g_host)
        sl.addWidget(g_scroll, 1)

        h.addWidget(side)

        main_area = QWidget()
        main_area.setStyleSheet(f"background: {BG};")
        ml = QVBoxLayout(main_area)
        ml.setContentsMargins(0, 0, 0, 0)
        ml.setSpacing(0)

        topbar = QFrame()
        topbar.setFixedHeight(70)
        topbar.setStyleSheet(f"""
            QFrame {{
                background: {PANEL};
                border-bottom: 1px solid {BORDER};
            }}
        """)
        tbl = QHBoxLayout(topbar)
        tbl.setContentsMargins(28, 0, 28, 0)
        tbl.setSpacing(16)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search games, genres, keywords...")
        self.search.setFixedHeight(40)
        self.search.setStyleSheet(f"""
            QLineEdit {{
                background: {PANEL_2};
                color: {TEXT};
                border: 1px solid {BORDER};
                padding: 0 16px;
                border-radius: 10px;
                font-size: 13px;
            }}
            QLineEdit:focus {{ border: 1px solid {ACCENT}; }}
        """)
        self.search.textChanged.connect(self._on_search)
        tbl.addWidget(self.search, 1)

        self.sync_btn = QPushButton("Sync")
        self.sync_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sync_btn.setFixedHeight(40)
        self.sync_btn.setStyleSheet(f"""
            QPushButton {{
                background: {PANEL_2};
                color: {TEXT};
                border: 1px solid {BORDER};
                padding: 0 18px;
                border-radius: 10px;
                font-weight: 600;
                font-size: 13px;
            }}
            QPushButton:hover {{
                background: {ACCENT};
                border-color: {ACCENT};
            }}
        """)
        self.sync_btn.clicked.connect(self._sync)
        tbl.addWidget(self.sync_btn)

        ml.addWidget(topbar)

        self.stack = QStackedWidget()
        ml.addWidget(self.stack, 1)

        dock = QWidget()
        dl = QVBoxLayout(dock)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(0)

        header = QWidget()
        hl = QHBoxLayout(header)
        hl.setContentsMargins(28, 22, 28, 12)
        self.section_title = QLabel("All Games")
        self.section_title.setStyleSheet(
            f"color: {TEXT}; font-size: 22px; font-weight: 700;"
        )
        hl.addWidget(self.section_title)
        hl.addStretch()
        self.count_lbl = QLabel("")
        self.count_lbl.setStyleSheet(f"color: {TEXT_DIM}; font-size: 12px;")
        hl.addWidget(self.count_lbl)
        dl.addWidget(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet(f"""
            QScrollArea {{ border: none; background: {BG}; }}
            QScrollBar:vertical {{
                background: {PANEL};
                width: 10px;
                border-radius: 5px;
            }}
            QScrollBar::handle:vertical {{
                background: {BORDER};
                border-radius: 5px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{ background: {ACCENT}; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0;
            }}
        """)
        self.grid_host = QWidget()
        self.grid_host.setStyleSheet(f"background: {BG};")
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(28, 8, 28, 28)
        self.grid.setSpacing(18)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.scroll.setWidget(self.grid_host)
        dl.addWidget(self.scroll, 1)
        self.stack.addWidget(dock)

        cargo = QWidget()
        cl = QVBoxLayout(cargo)
        cl.setContentsMargins(28, 22, 28, 28)
        cl.setSpacing(14)

        cargo_title = QLabel("Cargo")
        cargo_title.setStyleSheet(
            f"color: {TEXT}; font-size: 22px; font-weight: 700;"
        )
        cl.addWidget(cargo_title)

        self.lib_list = QListWidget()
        self.lib_list.setStyleSheet(f"""
            QListWidget {{
                background: {PANEL};
                color: {TEXT};
                border: 1px solid {BORDER};
                border-radius: 12px;
                padding: 8px;
                font-size: 14px;
            }}
            QListWidget::item {{
                padding: 12px 16px;
                border-radius: 8px;
                margin: 2px 0;
            }}
            QListWidget::item:hover {{ background: {PANEL_2}; }}
            QListWidget::item:selected {{
                background: {ACCENT};
                color: white;
            }}
        """)
        self.lib_list.itemDoubleClicked.connect(
            lambda it: self._play(it.data(Qt.ItemDataRole.UserRole))
        )
        cl.addWidget(self.lib_list, 1)

        self.stack.addWidget(cargo)

        h.addWidget(main_area, 1)

        sb = self.statusBar()
        sb.setStyleSheet(f"""
            QStatusBar {{
                background: {PANEL};
                color: {TEXT_DIM};
                border-top: 1px solid {BORDER};
                padding: 0 12px;
            }}
        """)
        self.status_msg = QLabel("Ready")
        self.status_msg.setStyleSheet(f"color: {TEXT_DIM}; font-size: 12px;")
        sb.addWidget(self.status_msg, 1)

        self.progress = QProgressBar()
        self.progress.setMaximum(100)
        self.progress.setFixedHeight(8)
        self.progress.setFixedWidth(220)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet(f"""
            QProgressBar {{
                background: {PANEL_2};
                border: none;
                border-radius: 4px;
            }}
            QProgressBar::chunk {{
                background: {ACCENT};
                border-radius: 4px;
            }}
        """)
        sb.addPermanentWidget(self.progress)

    def _switch_tab(self, key: str):
        for k, b in self.nav_buttons.items():
            b.setChecked(k == key)
        self.stack.setCurrentIndex(0 if key == "dock" else 1)
        if key == "cargo":
            self._refresh_library()

    def _set_genre(self, genre: str):
        self._current_genre = genre
        for g, chip in self.genre_chips.items():
            chip.setChecked(g == genre)
        self._refresh_grid()

    def _on_search(self, text: str):
        self._current_query = text
        self._refresh_grid()

    def _sync(self):
        self.sync_btn.setEnabled(False)
        self.status_msg.setText("Syncing catalogs...")
        self.sync_thread = SyncThread()
        self.sync_thread.done.connect(self._sync_done)
        self.sync_thread.error.connect(self._sync_error)
        self.sync_thread.start()

    def _sync_done(self, n: int):
        self.sync_btn.setEnabled(True)
        self.status_msg.setText(f"Synced {n} games")
        self._refresh_grid()

    def _sync_error(self, msg: str):
        self.sync_btn.setEnabled(True)
        self.status_msg.setText(f"Sync error: {msg}")

    def _refresh_grid(self):
        games = cache.search(self._current_query, self._current_genre)

        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self._cards = []

        cols = 4
        for i, g in enumerate(games):
            card = GameCard(g, self._install, self._play)
            self.grid.addWidget(card, i // cols, i % cols)
            self._cards.append(card)

        if self._current_query:
            self.section_title.setText(f'Results for "{self._current_query}"')
        elif self._current_genre != "All":
            self.section_title.setText(self._current_genre)
        else:
            self.section_title.setText("All Games")

        self.count_lbl.setText(f"{len(games)} games")

    def _refresh_library(self):
        self.lib_list.clear()
        installed = cache.installed_list()
        if not installed:
            self.status_msg.setText("No games installed yet")
            return
        for g in installed:
            it = QListWidgetItem(f"  {g['title']}     -     {g['id'].split(':')[0]}")
            it.setData(Qt.ItemDataRole.UserRole, g)
            self.lib_list.addItem(it)
        self.status_msg.setText(f"{len(installed)} games installed")

    def _install(self, game: dict):
        url = None
        for d in game.get("downloads", []):
            if d["type"] == "magnet":
                url = d["url"]
                break
            if d["type"] == "http":
                try:
                    from resolvers.hosts import resolve
                    r = resolve(d["url"])
                    if r.get("resolved"):
                        url = r["url"]
                        break
                except Exception:
                    continue

        if not url:
            QMessageBox.warning(self, "No source",
                                "No resolvable download source found.")
            return

        out = downloads_dir() / game["id"].replace(":", "_")
        out.mkdir(parents=True, exist_ok=True)

        self.progress.setValue(0)
        self.status_msg.setText(f"Downloading {game['title']}...")

        def prog(p):
            self.progress.setValue(int(p))

        def done():
            self.progress.setValue(100)
            cache.mark_installed(game, str(out), game["install"].get("exe") or "")
            self.status_msg.setText(f"Downloaded: {game['title']}")
            self._refresh_grid()
            self._refresh_library()

        def err(msg):
            QMessageBox.critical(self, "Download error", msg)
            self.status_msg.setText("Download failed")

        Download(url, out, prog, done, err).start()

    def _play(self, game: dict):
        path = game.get("path")
        exe = game.get("exe")
        if not path or not exe:
            QMessageBox.information(
                self, "Launch",
                "Pre-installed game - extract the archive, then run the "
                "game .exe manually from the extracted folder."
            )
            return
        try:
            launch(f"{path}/{exe}", path)
            self.status_msg.setText(f"Launched {game['title']}")
        except Exception as e:
            QMessageBox.critical(self, "Launch error", str(e))

    def showEvent(self, e):
        super().showEvent(e)
        self._refresh_grid()
        QTimer.singleShot(200, self._sync)
