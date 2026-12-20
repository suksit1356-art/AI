"""ตรวจว่าฟีเจอร์เดิมของแดชบอร์ดยังอยู่ครบและใช้งานได้ หลังเปลี่ยนหน้าหลักเป็น HUD"""
import os
import sys
import types
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtWidgets import QApplication, QMessageBox
    from optimizer import booster_hud, ui
    from optimizer.engine import PROFILES
except ImportError:
    ui = None

PROCS = [{"pid": p, "name": f"game{p}.exe", "memory": p * 1024 * 1024, "cpu": 1.5}
         for p in (100, 200)]
SNAP = {"cpu_percent": 95, "ram_percent": 92, "disk_percent": 50, "temperature": None,
        "gpu": {"available": True, "name": "GPU", "usage": 40, "temperature": 60},
        "processes": PROCS}


@unittest.skipIf(ui is None, "PySide6 unavailable")
class DashboardFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        patcher = mock.patch.object(ui, "collect_snapshot", lambda: dict(SNAP))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.win = ui.MainWindow()
        self.win.timer.stop()

    def test_metrics_shown(self):
        text = self.win.metrics.text()
        for part in ("CPU 95%", "RAM 92%", "Disk 50%", "CPU Temp ไม่รองรับ", "GPU GPU 40%"):
            self.assertIn(part, text)

    def test_process_table(self):
        self.assertEqual(self.win.table.rowCount(), 2)
        self.assertEqual(self.win.table.item(0, 1).text(), "game100.exe")
        self.assertEqual(self.win.table.item(0, 3).text(), "100.0")

    def test_all_profiles_and_recommendations(self):
        items = [self.win.profile.itemText(i) for i in range(self.win.profile.count())]
        self.assertEqual(items, list(PROFILES))
        self.assertIn("RAM ใกล้เต็ม", self.win.advice.text())
        self.win.profile.setCurrentText("Gaming")
        self.assertIn("โปรไฟล์ Gaming", self.win.advice.text())

    def _apply(self, button_priority, answer=QMessageBox.StandardButton.Yes if ui else None):
        self.win.table.selectRow(1)
        with mock.patch.object(ui, "os", types.SimpleNamespace(name="nt")), \
             mock.patch.object(ui.QMessageBox, "question", return_value=answer), \
             mock.patch.object(ui.QMessageBox, "information"), \
             mock.patch.object(ui.QMessageBox, "warning"), \
             mock.patch.object(ui.psutil, "Process") as proc, \
             mock.patch.object(ui, "set_process_priority", return_value="game200.exe") as setp:
            proc.return_value.name.return_value = "game200.exe"
            self.win.change_priority(button_priority)
        return setp

    def test_priority_change_and_restore(self):
        self._apply("Above normal").assert_called_once_with(200, "Above normal")
        self._apply("Normal").assert_called_once_with(200, "Normal")
        self.assertTrue(self.win.timer.isActive())  # กลับมารีเฟรชหลังทำรายการ

    def test_priority_cancel_does_nothing(self):
        self._apply("Above normal", QMessageBox.StandardButton.No).assert_not_called()

    def test_safety_note_present(self):
        labels = [w.text() for w in self.win.findChildren(type(self.win.metrics))]
        self.assertTrue(any("ไม่ปิด Process" in t for t in labels))


@unittest.skipIf(ui is None, "PySide6 unavailable")
class DashboardAccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_hud_menu_opens_dashboard(self):
        hud = booster_hud.HudWindow()
        self.addCleanup(hud.deleteLater)
        menu = hud.menuBar().actions()[0].menu()
        action = next(a for a in menu.actions() if "Priority" in a.text())
        action.trigger()
        self.assertIsInstance(hud.dashboard, ui.MainWindow)
        self.assertTrue(hud.dashboard.isVisible())
        hud.dashboard.close()

    def test_dashboard_flag(self):
        with mock.patch.object(sys, "argv", ["main.py", "--dashboard"]), \
             mock.patch.object(QApplication, "exec", return_value=0), \
             mock.patch.object(booster_hud, "QApplication", lambda argv: self.app):
            shown = []
            with mock.patch.object(ui.MainWindow, "show", lambda w: shown.append(w)):
                self.assertEqual(booster_hud.main(), 0)
        self.assertIsInstance(shown[0], ui.MainWindow)


if __name__ == "__main__":
    unittest.main()
