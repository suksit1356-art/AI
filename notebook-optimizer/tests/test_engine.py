import unittest

from optimizer.engine import analyze

GPU_OK = {"available": True, "temperature": 60}


class AnalyzeTests(unittest.TestCase):
    def titles(self, snapshot, profile="Balanced"):
        return [r.title for r in analyze(snapshot, profile)]

    def test_normal_state(self):
        self.assertEqual(self.titles({"gpu": GPU_OK}), ["ทรัพยากรอยู่ในเกณฑ์ปกติ"])

    def test_high_ram_and_cpu(self):
        titles = self.titles({"ram_percent": 95, "cpu_percent": 95, "gpu": GPU_OK})
        self.assertIn("RAM ใกล้เต็ม", titles)
        self.assertIn("CPU ทำงานหนัก", titles)

    def test_missing_gpu_is_reported(self):
        self.assertIn("ยังอ่านข้อมูล GPU ไม่ได้", self.titles({}))

    def test_gaming_profile_tip(self):
        self.assertIn("โปรไฟล์ Gaming", self.titles({"gpu": GPU_OK}, "Gaming"))


if __name__ == "__main__":
    unittest.main()
