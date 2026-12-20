import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtWidgets import QApplication
    from optimizer import ui
except ImportError:
    ui = None


@unittest.skipIf(ui is None, "PySide6 unavailable")
class TrayIconTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_app_icon_has_every_tray_size(self):
        icon = ui.make_app_icon()
        self.assertFalse(icon.isNull())
        for size in (16, 20, 24, 32):
            self.assertFalse(icon.pixmap(size, size).isNull(), size)

    def test_tray_uses_non_empty_icon(self):
        hud = ui.HudWindow()
        self.addCleanup(hud.shutdown)
        self.assertFalse(hud.tray.icon().isNull())
        self.assertFalse(hud.windowIcon().isNull())


if __name__ == "__main__":
    unittest.main()
