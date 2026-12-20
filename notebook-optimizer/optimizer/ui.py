"""หน้าต่างของโปรแกรม

- MainWindow: แดชบอร์ด ดู CPU/RAM/Disk, ตาราง Process, โปรไฟล์, คำแนะนำ และปรับ Priority
- HudWindow: หน้าจอหลัก Solar Booster HUD (solar_booster_hud.html) + ไอคอนข้างนาฬิกา + ตรวจจับเกม
    - ไม่ได้เล่นเกม + เปิดหน้าต่างอยู่        -> ภาพเคลื่อนไหว 60 เฟรม
    - กำลังเล่นเกม                           -> ภาพนิ่ง ไม่วาดอะไร
    - กำลังเล่นเกม แต่สลับมาเปิดดูหน้าต่าง  -> ภาพเคลื่อนไหว 30 เฟรม
    - ย่อหน้าต่าง หรือกดปิด (X)               -> ซ่อนไปที่ไอคอนข้างนาฬิกา
    - ออกจากโปรแกรมจริง: เมนู > ออก หรือคลิกขวาที่ไอคอน > ออก
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import psutil
import shiboken6
from PySide6.QtCore import QEvent, QPointF, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QBrush, QColor, QIcon, QPainter, QPixmap, QRadialGradient
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QApplication, QComboBox, QHBoxLayout, QLabel, QMainWindow, QMenu, QMessageBox,
    QPushButton, QSystemTrayIcon, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .actions import restore_normal_priority, set_process_priority
from .engine import PROFILES, analyze
from .monitor import _gpu_stats, _safe_temperature, collect_snapshot
from .presentmon import PresentMonReader


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("AI Notebook Resource Optimizer")
        self.resize(1000, 720)
        self.snapshot: dict = {}

        root = QWidget()
        layout = QVBoxLayout(root)
        self.setCentralWidget(root)

        heading = QLabel("AI Notebook Resource Optimizer")
        heading.setStyleSheet("font-size: 22px; font-weight: 700;")
        layout.addWidget(heading)

        self.profile = QComboBox()
        self.profile.addItems(PROFILES.keys())
        layout.addWidget(QLabel("โปรไฟล์การใช้งาน"))
        self.profile.currentTextChanged.connect(lambda _: self.refresh())
        layout.addWidget(self.profile)

        self.metrics = QLabel("กำลังอ่านข้อมูลเครื่อง...")
        self.metrics.setStyleSheet("font-size: 15px; padding: 10px;")
        layout.addWidget(self.metrics)

        layout.addWidget(QLabel("คำแนะนำจากระบบวิเคราะห์"))
        self.advice = QLabel("รอข้อมูล...")
        self.advice.setWordWrap(True)
        layout.addWidget(self.advice)

        layout.addWidget(QLabel("Process ที่ใช้ทรัพยากรสูง"))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["PID", "ชื่อโปรแกรม", "CPU %", "RAM MB"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        buttons = QHBoxLayout()
        self.priority = QComboBox()
        self.priority.addItems(["Above normal", "Normal"])
        apply_button = QPushButton("ปรับ Priority ของ Process ที่เลือก")
        restore_button = QPushButton("คืนค่า Normal")
        apply_button.clicked.connect(lambda: self.change_priority(self.priority.currentText()))
        restore_button.clicked.connect(lambda: self.change_priority("Normal"))
        buttons.addWidget(self.priority)
        buttons.addWidget(apply_button)
        buttons.addWidget(restore_button)
        layout.addLayout(buttons)

        note = QLabel("ความปลอดภัย: โปรแกรมไม่ปิด Process ไม่แก้ Registry และไม่เปลี่ยนการตั้งค่าระบบโดยอัตโนมัติ")
        note.setWordWrap(True)
        note.setStyleSheet("color: #b07020;")
        layout.addWidget(note)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(2000)
        self.refresh()

    def refresh(self) -> None:
        try:
            self.snapshot = collect_snapshot()
            s = self.snapshot
            temp = f"{s['temperature']:.0f} °C" if s["temperature"] is not None else "ไม่รองรับ"
            gpu = s["gpu"]
            gpu_text = f"{gpu.get('name', 'GPU')} {gpu.get('usage', 0):.0f}%" if gpu.get("available") else "ไม่พบข้อมูล"
            self.metrics.setText(
                f"CPU {s['cpu_percent']:.0f}%  |  RAM {s['ram_percent']:.0f}%  |  "
                f"Disk {s['disk_percent']:.0f}%  |  CPU Temp {temp}  |  GPU {gpu_text}"
            )
            recommendations = analyze(s, self.profile.currentText())
            self.advice.setText("\n\n".join(
                f"[{r.level.upper()}] {r.title}\n{r.detail}" for r in recommendations
            ))

            # Rows are re-sorted every refresh: keep the selection on the same PID,
            # otherwise the priority button could hit a different process.
            selected_pid = self.selected_pid()
            rows = s["processes"]
            self.table.clearSelection()
            self.table.setRowCount(len(rows))
            for row, proc in enumerate(rows):
                values = [
                    str(proc["pid"]), proc["name"], f"{proc['cpu']:.1f}",
                    f"{proc['memory'] / (1024 * 1024):.1f}",
                ]
                for col, value in enumerate(values):
                    self.table.setItem(row, col, QTableWidgetItem(value))
                if proc["pid"] == selected_pid:
                    self.table.selectRow(row)
        except Exception as exc:
            self.metrics.setText(f"อ่านข้อมูลไม่สำเร็จ: {exc}")

    def selected_pid(self) -> int | None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return None
        item = self.table.item(rows[0].row(), 0)
        return int(item.text()) if item is not None else None

    def change_priority(self, priority: str) -> None:
        if os.name != "nt":
            QMessageBox.warning(self, "ไม่รองรับ", "การปรับ Priority ใช้ได้เฉพาะ Windows")
            return
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            QMessageBox.information(self, "เลือก Process", "กรุณาเลือก Process ในตารางก่อน")
            return
        pid_item = self.table.item(rows[0].row(), 0)
        name_item = self.table.item(rows[0].row(), 1)
        if pid_item is None or name_item is None:
            return
        pid, name = int(pid_item.text()), name_item.text()
        # Pause refreshes while the dialog is open so the table cannot shift underneath it.
        self.timer.stop()
        try:
            self._confirm_and_apply(pid, name, priority)
        finally:
            self.timer.start(2000)

    def _confirm_and_apply(self, pid: int, name: str, priority: str) -> None:
        answer = QMessageBox.question(
            self, "ยืนยันการเปลี่ยน Priority",
            f"ต้องการตั้ง {name} (PID {pid}) เป็น {priority} หรือไม่?\n"
            "ควรทำเฉพาะเกมหรือโปรแกรมที่คุณรู้จักเท่านั้น",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            if psutil.Process(pid).name() != name:
                QMessageBox.warning(self, "Process เปลี่ยนไปแล้ว",
                    f"PID {pid} ไม่ใช่ {name} แล้ว จึงยกเลิกการทำรายการ")
                return
            actual_name = set_process_priority(pid, priority)
            QMessageBox.information(self, "สำเร็จ", f"ตั้ง Priority ของ {actual_name} เป็น {priority} แล้ว")
        except (OSError, psutil.Error, ValueError) as exc:
            QMessageBox.warning(self, "ทำรายการไม่ได้", str(exc))


# ===========================================================================
# Solar Booster HUD (หน้าจอหลัก)
# ===========================================================================
HERE = Path(__file__).resolve().parent
HUD_FILE = HERE / "solar_booster_hud.html"
GAMES_FILE = HERE.parent / "games.txt"

FPS_NORMAL = 60          # ตอนไม่ได้เล่นเกม
FPS_WHILE_GAME = 30      # ตอนเล่นเกมแต่สลับมาเปิดดู (หน้าเว็บรองรับ 15 / 30 / 60)

DEFAULT_GAMES = """# ใส่ชื่อไฟล์ .exe ของเกม บรรทัดละเกม (ตัวพิมพ์เล็ก/ใหญ่ไม่มีผล)
GTA5.exe
GTA5_Enhanced.exe
RobloxPlayerBeta.exe
VALORANT-Win64-Shipping.exe
cs2.exe
"""


def load_games():
    if not GAMES_FILE.exists():
        GAMES_FILE.write_text(DEFAULT_GAMES, "utf-8")
    names = set()
    for line in GAMES_FILE.read_text("utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            names.add(line.lower())
    return names


# ---------------------------------------------------------------------------
# จุดต่อข้อมูลจริง: ใส่โค้ดของโปรแกรมคุณตรงนี้ ค่าไหนยังไม่มีให้คืน None
# หน้าจอจะใช้ข้อมูลจำลองแทนเฉพาะค่าที่ยังเป็น None
# ---------------------------------------------------------------------------
def read_gpu_percent():
    gpu = _gpu_stats()  # NVIDIA ผ่าน NVML จาก monitor.py; ยี่ห้ออื่นคืน None
    return gpu.get("usage") if gpu.get("available") else None


def read_cpu_temp_c():
    return _safe_temperature()  # Windows ส่วนใหญ่คืน None -> หน้าจอใช้ค่าจำลอง


FRAMES = PresentMonReader()


def read_frame_ratio():
    """เวลาเฟรมที่แย่ที่สุดในวินาทีนี้ หารด้วยเวลาเฟรมปกติ (เช่น 2.8 = ค้าง 2.8 เท่า)
    อ่านจาก PresentMon ขณะเล่นเกม; ไม่มี PresentMon หรือไม่มีเกม -> None"""
    return FRAMES.frame_ratio()


def make_app_icon() -> QIcon:
    """วาดไอคอนดวงอาทิตย์เอง ไม่พึ่งไอคอนของ style (บาง style บน Windows คืนไอคอนว่าง
    ทำให้ไอคอนข้างนาฬิกาไม่แสดงเลย)"""
    icon = QIcon()
    for size in (16, 20, 24, 32, 48, 64, 256):
        pix = QPixmap(size, size)
        pix.fill(Qt.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.Antialiasing)
        c = size / 2
        glow = QRadialGradient(QPointF(c, c), c)
        glow.setColorAt(0.0, QColor("#fff3b0"))
        glow.setColorAt(0.55, QColor("#f59e0b"))
        glow.setColorAt(1.0, QColor("#ea580c"))
        painter.setBrush(QBrush(glow))
        painter.setPen(QColor("#9a3412"))
        margin = max(1.0, size * 0.06)
        painter.drawEllipse(QPointF(c, c), c - margin, c - margin)
        painter.end()
        icon.addPixmap(pix)
    return icon


class HudWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Solar Booster HUD")
        self.setWindowIcon(make_app_icon())
        self._hint_shown = False
        self.resize(1280, 800)

        self.ready = False
        self.game_running = False
        self.games = load_games()
        self.last_state = None

        self.view = QWebEngineView(self)
        self.setCentralWidget(self.view)
        self.view.loadFinished.connect(self.on_loaded)
        self.view.load(QUrl.fromLocalFile(str(HUD_FILE)))

        self.setup_tray()
        # ทางเข้าแดชบอร์ดเดิมที่ไม่ต้องพึ่งไอคอนข้างนาฬิกา (บางเครื่องไม่มีถาดไอคอน)
        menu = self.menuBar().addMenu("เมนู")
        menu.addAction("แดชบอร์ด / ปรับ Priority", self.show_dashboard)
        menu.addAction("ออก", QApplication.quit)
        if not FRAMES.available:
            self.tray.setToolTip("Solar Booster HUD · ไม่พบ PresentMon (ค่ากระตุกเฟรมเป็นค่าจำลอง)")

        psutil.cpu_percent(None)  # ครั้งแรกคืน 0 เสมอ เรียกทิ้งไว้ก่อน
        self.data_timer = QTimer(self, interval=1000, timeout=self.push_data)
        self.data_timer.start()
        self.game_timer = QTimer(self, interval=2000, timeout=self.check_game)
        self.game_timer.start()

    def shutdown(self):
        """ปิดตัวให้เรียบร้อย: หยุดตัวจับเวลา ซ่อนไอคอน แล้วลบหน้าต่างทันที"""
        self.data_timer.stop()
        self.game_timer.stop()
        self.tray.hide()
        dashboard = getattr(self, "dashboard", None)
        if dashboard is not None:
            shiboken6.delete(dashboard)
            self.dashboard = None
        shiboken6.delete(self)

    # ---------- ไอคอนข้างนาฬิกา ----------
    def setup_tray(self):
        self.tray = QSystemTrayIcon(make_app_icon(), self)
        self.tray.setToolTip("Solar Booster HUD")
        menu = QMenu(self)
        show = QAction("เปิดหน้าต่าง", self, triggered=self.show_window)
        dashboard = QAction("แดชบอร์ด / ปรับ Priority", self, triggered=self.show_dashboard)
        quit_ = QAction("ออก", self, triggered=QApplication.quit)
        menu.addAction(show)
        menu.addAction(dashboard)
        menu.addAction(quit_)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(
            lambda reason: self.show_window() if reason == QSystemTrayIcon.Trigger else None
        )
        self.tray.show()

    def show_dashboard(self):
        if getattr(self, "dashboard", None) is None:
            self.dashboard = MainWindow()
        self.dashboard.showNormal()
        self.dashboard.raise_()
        self.dashboard.activateWindow()

    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.apply_motion()

    def hide_to_tray(self):
        self.hide()
        if not self._hint_shown:
            self._hint_shown = True
            # Windows 11 ซ่อนไอคอนใหม่ไว้ใต้ลูกศร ^ ข้างนาฬิกา บอกผู้ใช้ครั้งแรก
            self.tray.showMessage(
                "Solar Booster HUD ยังทำงานอยู่",
                "ไอคอนอยู่ข้างนาฬิกา ถ้าไม่เห็นให้กดลูกศร ^ (Show hidden icons)",
                make_app_icon(), 5000,
            )

    def closeEvent(self, event):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            event.accept()
            return
        event.ignore()
        self.hide_to_tray()
        self.apply_motion()

    def changeEvent(self, event):
        if event.type() in (QEvent.WindowStateChange, QEvent.ActivationChange):
            if (event.type() == QEvent.WindowStateChange and self.isMinimized()
                    and QSystemTrayIcon.isSystemTrayAvailable()):
                QTimer.singleShot(0, self.hide_to_tray)
            QTimer.singleShot(0, self.apply_motion)
        super().changeEvent(event)

    # ---------- สลับภาพนิ่ง / ภาพเคลื่อนไหว ----------
    def js(self, code):
        if self.ready:
            self.view.page().runJavaScript(code)

    def on_loaded(self, ok):
        self.ready = ok
        self.last_state = None
        self.apply_motion()

    def apply_motion(self):
        if not self.ready:
            return
        on_screen = self.isVisible() and not self.isMinimized()
        if not on_screen:
            motion, fps = False, FPS_NORMAL
        elif self.game_running:
            motion, fps = self.isActiveWindow(), FPS_WHILE_GAME
        else:
            motion, fps = True, FPS_NORMAL

        state = (self.game_running, motion, fps)
        if state == self.last_state:
            return
        self.last_state = state
        self.js(
            f"BoosterAPI.setGameMode({str(self.game_running).lower()});"
            f"BoosterAPI.setFps({fps});"
            f"BoosterAPI.setMotion({str(motion).lower()});"
        )

    def check_game(self):
        found = set()
        for p in psutil.process_iter(["name"]):
            name = p.info.get("name") or ""
            if name.lower() in self.games:
                found.add(name)  # ชื่อจริงตามที่ Windows รายงาน ใช้ส่งให้ PresentMon
        running = bool(found)
        if running:
            FRAMES.start(found)
        else:
            FRAMES.stop()
        if FRAMES.error:
            self.tray.setToolTip(f"Solar Booster HUD · PresentMon: {FRAMES.error}")
        if running != self.game_running:
            self.game_running = running
            self.apply_motion()

    # ---------- ส่งข้อมูลจริงเข้าหน้าจอ วินาทีละครั้ง ----------
    def push_data(self):
        if not (self.isVisible() and not self.isMinimized()):
            return  # ซ่อนอยู่ ไม่มีใครดู ไม่ต้องส่ง
        snap = {
            "cpu": psutil.cpu_percent(None),
            "ram": psutil.virtual_memory().percent,
        }
        for key, reader in (("gpu", read_gpu_percent), ("tempC", read_cpu_temp_c), ("frameRatio", read_frame_ratio)):
            value = reader()
            if value is not None:
                snap[key] = value
        self.js(f"BoosterAPI.pushSnapshot({json.dumps(snap)});")
