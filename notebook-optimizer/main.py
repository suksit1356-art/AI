"""จุดเริ่มโปรแกรม AI Notebook Resource Optimizer

python main.py               เปิดหน้าจอหลัก Solar Booster HUD
python main.py --dashboard   เปิดแดชบอร์ดเดิมอย่างเดียว
"""
import sys

from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from optimizer.ui import FRAMES, HUD_FILE, HudWindow, MainWindow, make_app_icon


def main() -> int:
    if "--dashboard" in sys.argv:
        # เปิดหน้าจอเดิมแบบเดียวกับก่อนมี HUD ทุกประการ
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


if __name__ == "__main__":
    raise SystemExit(main())
