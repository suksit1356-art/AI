"""อ่านเวลาเฟรมจริงจาก PresentMon (Intel, Windows) เพื่อคำนวณค่ากระตุกของเฟรม

PresentMon ไม่มากับ Windows ต้องดาวน์โหลด PresentMon-x.y.z-x64.exe เอง แล้ว
  - วางไว้ในโฟลเดอร์ tools ข้าง main.py หรือ
  - ตั้งตัวแปรสภาพแวดล้อม PRESENTMON_PATH ให้ชี้ไปที่ไฟล์ .exe
PresentMon ต้องรันแบบ Administrator หรือผู้ใช้อยู่ในกลุ่ม "Performance Log Users"
ถ้าหาไม่เจอหรือรันไม่ได้ จะคืน None และหน้าจอใช้ค่าจำลองต่อไป
"""
from __future__ import annotations

import csv
import os
import shutil
import statistics
import subprocess
import threading
import time
from collections import deque
from pathlib import Path
from typing import Iterable

SESSION_NAME = "SolarBoosterHUD"
FRAME_COLUMNS = ("MsBetweenPresents", "FrameTime")  # 2.x ปัจจุบัน / 2.0 เดิม
WINDOW_SECONDS = 1.0     # หาเฟรมที่แย่ที่สุดในช่วงนี้
BASELINE_SECONDS = 5.0   # เวลาเฟรมปกติ = มัธยฐานของช่วงนี้
RETRY_SECONDS = 30.0     # ถ้า PresentMon หยุดเอง (เช่น ไม่มีสิทธิ์) รอก่อนลองใหม่

TOOLS_DIR = Path(__file__).resolve().parent.parent / "tools"


def find_presentmon() -> str | None:
    env = os.environ.get("PRESENTMON_PATH")
    if env and Path(env).is_file():
        return env
    if TOOLS_DIR.is_dir():
        found = sorted(TOOLS_DIR.glob("PresentMon*.exe"), reverse=True)  # เวอร์ชันใหม่สุดก่อน
        if found:
            return str(found[0])
    return shutil.which("PresentMon") or shutil.which("PresentMon.exe")


class FrameStats:
    """เก็บเวลาเฟรมล่าสุด แล้วคำนวณ (เฟรมที่แย่สุดใน 1 วินาที) / (เฟรมปกติ)"""

    def __init__(self) -> None:
        self._frames: deque[tuple[float, float]] = deque()
        self._lock = threading.Lock()

    def add(self, frame_ms: float, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        with self._lock:
            self._frames.append((now, frame_ms))
            while self._frames and now - self._frames[0][0] > BASELINE_SECONDS:
                self._frames.popleft()

    def ratio(self, now: float | None = None) -> float | None:
        now = time.monotonic() if now is None else now
        with self._lock:
            recent = [ms for t, ms in self._frames if now - t <= WINDOW_SECONDS]
            baseline = [ms for t, ms in self._frames if now - t <= BASELINE_SECONDS]
        if not recent:
            return None  # ไม่มีเฟรมใหม่ (เกมปิด/ย่อ หรือ PresentMon หยุด)
        normal = statistics.median(baseline)
        if normal <= 0:
            return None
        return round(max(recent) / normal, 2)

    def clear(self) -> None:
        with self._lock:
            self._frames.clear()


def parse_csv_lines(lines: Iterable[str], stats: FrameStats) -> None:
    """อ่าน CSV จาก PresentMon ทีละบรรทัด ข้ามบรรทัดที่ไม่ใช่ข้อมูลเฟรม"""
    column = None
    for row in csv.reader(lines):
        if not row:
            continue
        if column is None:
            for name in FRAME_COLUMNS:
                if name in row:
                    column = row.index(name)
                    break
            continue  # ยังไม่เจอหัวตาราง (หรือนี่คือหัวตาราง)
        if column >= len(row):
            continue
        try:
            frame_ms = float(row[column])
        except ValueError:
            continue  # เช่น "NA"
        if frame_ms > 0:
            stats.add(frame_ms)


class PresentMonReader:
    """รัน PresentMon เฉพาะตอนเกมทำงาน แล้วอ่านเวลาเฟรมอยู่เบื้องหลัง"""

    def __init__(self, executable: str | None = None) -> None:
        self.executable = executable or find_presentmon()
        self.stats = FrameStats()
        self.error: str | None = None if self.executable else "ไม่พบ PresentMon"
        self._proc: subprocess.Popen | None = None
        self._games: tuple[str, ...] = ()
        self._started_at = float("-inf")

    @property
    def available(self) -> bool:
        return self.executable is not None

    @property
    def running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def start(self, games: Iterable[str]) -> None:
        """เริ่มจับเฟรมของเกมที่ระบุ (ชื่อไฟล์ .exe)"""
        games = tuple(sorted(games))
        if not self.available or (self.running and games == self._games):
            return
        if games == self._games and time.monotonic() - self._started_at < RETRY_SECONDS:
            return  # เพิ่งล้มเหลวกับเกมชุดเดิม อย่าเปิดซ้ำทุก 2 วินาที
        self.stop()
        self._games = games
        self._started_at = time.monotonic()
        cmd = [self.executable, "--output_stdout", "--no_console_stats",
               "--session_name", SESSION_NAME, "--stop_existing_session",
               "--no_track_gpu", "--no_track_input", "--no_track_display"]
        for name in games:
            cmd += ["--process_name", name]
        try:
            self._proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                encoding="utf-8", errors="replace", bufsize=1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except OSError as exc:
            self.error = f"รัน PresentMon ไม่ได้: {exc}"
            self._proc = None
            return
        self.error = None
        proc = self._proc
        threading.Thread(target=self._read, args=(proc,), daemon=True).start()

    def _read(self, proc: subprocess.Popen) -> None:
        parse_csv_lines(proc.stdout, self.stats)
        code = proc.wait()
        detail = (proc.stderr.read() or "").strip().splitlines()
        proc.stdout.close()
        proc.stderr.close()
        if proc is self._proc and code != 0:
            self.error = detail[-1] if detail else f"PresentMon หยุดทำงาน (รหัส {code})"

    def stop(self) -> None:
        self._games = ()
        proc, self._proc = self._proc, None
        self.stats.clear()
        if proc is None:
            return
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
        # ปิด ETW session ที่อาจค้างอยู่หลังถูกสั่งหยุด
        if os.name == "nt":
            try:
                subprocess.run(
                    [self.executable, "--session_name", SESSION_NAME,
                     "--terminate_existing_session"],
                    capture_output=True, timeout=5,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            except (OSError, subprocess.TimeoutExpired):
                pass

    def frame_ratio(self) -> float | None:
        return self.stats.ratio() if self.running else None
