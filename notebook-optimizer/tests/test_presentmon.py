import os
import stat
import sys
import tempfile
import time
import unittest

from optimizer.presentmon import FrameStats, PresentMonReader, parse_csv_lines

HEADER = "Application,ProcessID,SwapChainAddress,PresentRuntime,MsBetweenPresents,MsInPresentAPI\n"


def row(ms):
    return f"game.exe,1234,0x1,DXGI,{ms},0.1\n"


class FrameStatsTests(unittest.TestCase):
    def test_spike_ratio_against_median(self):
        stats = FrameStats()
        for i in range(240):  # 4 วินาทีที่ 60 FPS
            stats.add(16.7, now=i / 60)
        stats.add(50.1, now=4.0)  # เฟรมค้าง 3 เท่า
        self.assertAlmostEqual(stats.ratio(now=4.0), 3.0, places=1)

    def test_smooth_frames_near_one(self):
        stats = FrameStats()
        for i in range(120):
            stats.add(16.7, now=i / 60)
        self.assertEqual(stats.ratio(now=2.0), 1.0)

    def test_no_recent_frames_returns_none(self):
        stats = FrameStats()
        stats.add(16.7, now=0.0)
        self.assertIsNone(stats.ratio(now=3.0))


class ParseTests(unittest.TestCase):
    def test_skips_noise_and_na(self):
        stats = FrameStats()
        lines = ["Started recording\n", HEADER, row(16.0), row("NA"), row(32.0)]
        parse_csv_lines(lines, stats)
        self.assertEqual([ms for _, ms in stats._frames], [16.0, 32.0])

    def test_v2_frametime_column(self):
        stats = FrameStats()
        parse_csv_lines(["Application,ProcessID,FrameTime\n", "g.exe,1,20.0\n"], stats)
        self.assertEqual([ms for _, ms in stats._frames], [20.0])


class ReaderTests(unittest.TestCase):
    def make_fake(self, code):
        """PresentMon ปลอม: สคริปต์ Python ห่อด้วย .cmd (Windows) หรือ shell (อื่นๆ)"""
        folder = tempfile.mkdtemp()
        script = os.path.join(folder, "fake_presentmon.py")
        with open(script, "w", encoding="utf-8") as f:
            f.write(code)
        if os.name == "nt":
            path = os.path.join(folder, "PresentMon.cmd")
            body = f'@"{sys.executable}" "{script}" %*\r\n'
        else:
            path = os.path.join(folder, "PresentMon")
            body = f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n'
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)
        os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
        return path

    def test_reads_frames_from_process(self):
        code = (
            "import sys, time\n"
            f"print({HEADER.strip()!r})\n"
            "for _ in range(30): print('game.exe,1,0x1,DXGI,16.7,0.1')\n"
            "print('game.exe,1,0x1,DXGI,50.1,0.1')\n"
            "sys.stdout.flush(); time.sleep(5)\n"
        )
        reader = PresentMonReader(self.make_fake(code))
        reader.start({"game.exe"})
        self.addCleanup(reader.stop)
        deadline = time.monotonic() + 3
        ratio = None
        while time.monotonic() < deadline and ratio is None:
            time.sleep(0.05)
            ratio = reader.frame_ratio()
            if ratio is not None and ratio < 2.9:
                ratio = None  # ยังอ่านไม่ถึงเฟรมค้าง
        self.assertAlmostEqual(ratio, 3.0, places=1)
        reader.stop()
        self.assertIsNone(reader.frame_ratio())

    def test_failure_reports_error_and_does_not_respawn(self):
        reader = PresentMonReader(self.make_fake(
            "import sys\nprint('access denied', file=sys.stderr)\nsys.exit(5)\n"))
        reader.start({"game.exe"})
        deadline = time.monotonic() + 5
        while reader.error is None and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertEqual(reader.error, "access denied")
        self.assertIsNone(reader.frame_ratio())
        first = reader._proc
        reader.start({"game.exe"})
        self.assertIs(reader._proc, first)

    def test_missing_executable(self):
        reader = PresentMonReader(None)
        reader.executable = None
        reader.start({"game.exe"})
        self.assertFalse(reader.available)
        self.assertIsNone(reader.frame_ratio())


if __name__ == "__main__":
    unittest.main()
