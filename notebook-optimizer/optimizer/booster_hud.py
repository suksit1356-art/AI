"""
booster_hud.py - หน้าต่าง Solar Booster HUD (หน้าตาจาก Gemini) บน PySide6

การทำงาน
  - ไม่ได้เล่นเกม + เปิดหน้าต่างอยู่   -> ภาพเคลื่อนไหว 60 เฟรม
  - กำลังเล่นเกม                      -> ทำงานเบื้องหลัง ภาพนิ่ง ไม่วาดอะไร (0 เฟรม)
  - กำลังเล่นเกม แต่สลับมาเปิดดูหน้าต่าง -> ภาพเคลื่อนไหว (FPS_WHILE_GAME) แล้วกลับเป็นภาพนิ่งเมื่อกลับไปที่เกม
  - ย่อหน้าต่าง หรือกดปิด (X)          -> ซ่อนไปที่ไอคอนข้างนาฬิกา ไม่วาดอะไร
  - ออกจากโปรแกรมจริง: คลิกขวาที่ไอคอน > ออก

รันผ่าน main.py ของโปรแกรม (python main.py)
รายชื่อเกมอยู่ในไฟล์ games.txt ข้าง main.py (สร้างให้อัตโนมัติครั้งแรก) ใส่ชื่อไฟล์ .exe บรรทัดละเกม
แดชบอร์ดเดิม (ปรับ Priority) เปิดได้จากเมนูคลิกขวาที่ไอคอนข้างนาฬิกา
"""

import json
import sys
from pathlib import Path

import psutil
import shiboken6
from PySide6.QtCore import QEvent, QPointF, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QBrush, QColor, QIcon, QPainter, QPixmap, QRadialGradient
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QMainWindow, QMenu, QSystemTrayIcon

from .monitor import _gpu_stats, _safe_temperature
from .presentmon import PresentMonReader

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
        from .ui import MainWindow  # หน้าจอเดิม สำหรับดู Process และปรับ Priority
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


def main() -> int:
    if "--dashboard" in sys.argv:
        # เปิดหน้าจอเดิมแบบเดียวกับก่อนมี HUD ทุกประการ
        from .ui import MainWindow
        app = QApplication(sys.argv)
        app.setApplicationName("AI Notebook Resource Optimizer")
        window = MainWindow()
        window.show()
        return app.exec()
    if not HUD_FILE.exists():
        sys.exit(f"ไม่พบ {HUD_FILE.name} ในโฟลเดอร์ optimizer")
    app = QApplication(sys.argv)
    app.setApplicationName("AI Notebook Resource Optimizer")
    app.setWindowIcon(make_app_icon())
    # ถ้าไม่มีไอคอนข้างนาฬิกา การกด X ต้องออกจากโปรแกรมได้จริง ไม่ใช่ซ่อนจนหาไม่เจอ
    app.setQuitOnLastWindowClosed(not QSystemTrayIcon.isSystemTrayAvailable())
    app.aboutToQuit.connect(FRAMES.stop)
    win = HudWindow()
    win.show()
    code = app.exec()
    # ลบหน้าต่าง (และหน้าเว็บข้างใน) ก่อน QApplication ถูกทำลาย
    # ไม่งั้น Qt WebEngine เตือน "WebEnginePage still not deleted" และอาจพังตอนปิดโปรแกรม
    win.shutdown()
    return code
