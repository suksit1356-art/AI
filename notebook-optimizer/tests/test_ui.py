import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtWidgets import QApplication
    from optimizer import ui
except ImportError:  # Qt not installed or no display libs
    ui = None


@unittest.skipIf(ui is None, "PySide6 unavailable")
class SelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_selection_follows_pid_after_resort(self):
        procs = [{"pid": p, "name": f"p{p}", "memory": 0, "cpu": 0.0} for p in (10, 20, 30)]
        snap = {"cpu_percent": 0, "ram_percent": 0, "disk_percent": 0,
                "temperature": None, "gpu": {"available": False}, "processes": procs}
        original = ui.collect_snapshot
        ui.collect_snapshot = lambda: dict(snap, processes=list(snap["processes"]))
        try:
            window = ui.MainWindow()
            window.timer.stop()
            window.table.selectRow(1)
            self.assertEqual(window.selected_pid(), 20)
            snap["processes"] = [procs[1], procs[2], procs[0]]  # PID 20 moves to row 0
            window.refresh()
            self.assertEqual(window.selected_pid(), 20)
            snap["processes"] = [procs[0], procs[2]]  # PID 20 exits
            window.refresh()
            self.assertIsNone(window.selected_pid())
        finally:
            ui.collect_snapshot = original


if __name__ == "__main__":
    unittest.main()
