"""ตรวจไอคอนข้างนาฬิกาบน Windows จริง (ไม่ใช้ offscreen) ใช้ใน CI"""
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QStyle

sys.path.insert(0, ".")
from optimizer import booster_hud  # noqa: E402

app = QApplication(sys.argv)
print("platform:", app.platformName(), "style:", app.style().name())
print("system tray available:", booster_hud.QSystemTrayIcon.isSystemTrayAvailable())
old = app.style().standardIcon(QStyle.SP_ComputerIcon)
print("old SP_ComputerIcon null:", old.isNull(), "sizes:", old.availableSizes())
hud = booster_hud.HudWindow()
hud.show()
result = {}


def check():
    result["visible"] = hud.tray.isVisible()
    result["icon_null"] = hud.tray.icon().isNull()
    result["geometry"] = hud.tray.geometry()
    print("tray:", result)
    hud.shutdown()
    app.quit()


QTimer.singleShot(3000, check)
app.exec()
if not booster_hud.QSystemTrayIcon.isSystemTrayAvailable():
    sys.exit("ไม่มีถาดไอคอน (system tray) บนเครื่องนี้")
if result.get("icon_null") or not result.get("visible"):
    sys.exit("ไอคอนข้างนาฬิกาไม่แสดง")
print("ไอคอนข้างนาฬิกาแสดงได้")
