import os
import subprocess
import sys
import unittest

import psutil

from optimizer import actions


class ActionsTests(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "non-Windows guard")
    def test_rejects_non_windows(self):
        with self.assertRaises(OSError):
            actions.set_process_priority(os.getpid(), "Normal")

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_rejects_unknown_priority(self):
        with self.assertRaises(ValueError):
            actions.set_process_priority(os.getpid(), "Realtime")

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_real_priority_change_and_restore(self):
        # Process ทิ้งได้ของเราเอง ไม่แตะ Process อื่นในเครื่อง
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        self.addCleanup(child.kill)
        proc = psutil.Process(child.pid)
        # ไม่สมมติค่าเริ่มต้น: เครื่อง CI ของ GitHub เริ่มที่ Below normal

        name = actions.set_process_priority(child.pid, "Above normal")
        self.assertEqual(name.lower(), proc.name().lower())
        self.assertEqual(proc.nice(), psutil.ABOVE_NORMAL_PRIORITY_CLASS)

        actions.restore_normal_priority(child.pid)
        self.assertEqual(proc.nice(), psutil.NORMAL_PRIORITY_CLASS)


if __name__ == "__main__":
    unittest.main()
