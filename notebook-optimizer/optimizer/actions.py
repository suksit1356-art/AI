from __future__ import annotations

import os

import psutil


_ALLOWED_PRIORITIES = {
    "Normal": psutil.NORMAL_PRIORITY_CLASS,
    "Above normal": psutil.ABOVE_NORMAL_PRIORITY_CLASS,
}


def set_process_priority(pid: int, priority_name: str) -> str:
    if os.name != "nt":
        raise OSError("การปรับ Priority รองรับเฉพาะ Windows")
    if priority_name not in _ALLOWED_PRIORITIES:
        raise ValueError("Priority นี้ไม่ได้รับอนุญาต")
    process = psutil.Process(pid)
    process.nice(_ALLOWED_PRIORITIES[priority_name])
    return process.name()


def restore_normal_priority(pid: int) -> str:
    return set_process_priority(pid, "Normal")
