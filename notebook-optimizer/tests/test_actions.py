import os
import unittest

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


if __name__ == "__main__":
    unittest.main()
