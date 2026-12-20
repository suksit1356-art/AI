from __future__ import annotations

import os
import platform
from typing import Any

import psutil


def _safe_temperature() -> float | None:
    """Return an available CPU temperature, if the platform exposes one."""
    try:
        sensors = psutil.sensors_temperatures()
        for entries in sensors.values():
            for entry in entries:
                if entry.current is not None:
                    return float(entry.current)
    except (AttributeError, OSError, RuntimeError):
        pass
    return None


def _gpu_stats() -> dict[str, Any]:
    try:
        import pynvml

        pynvml.nvmlInit()
        try:
            handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            util = pynvml.nvmlDeviceGetUtilizationRates(handle)
            memory = pynvml.nvmlDeviceGetMemoryInfo(handle)
            try:
                temperature = pynvml.nvmlDeviceGetTemperature(
                    handle, pynvml.NVML_TEMPERATURE_GPU
                )
            except pynvml.NVMLError:
                temperature = None
            return {
                "name": pynvml.nvmlDeviceGetName(handle),
                "usage": float(util.gpu),
                "memory_used": int(memory.used),
                "memory_total": int(memory.total),
                "temperature": temperature,
                "available": True,
            }
        finally:
            pynvml.nvmlShutdown()
    except Exception:
        return {"available": False}


def collect_snapshot() -> dict[str, Any]:
    memory = psutil.virtual_memory()
    # On Windows "/" means the current drive; check the system drive explicitly.
    disk_root = os.environ.get("SystemDrive", "C:") + "\\" if os.name == "nt" else "/"
    disk = psutil.disk_usage(disk_root)
    processes = []
    for proc in psutil.process_iter(["pid", "name", "memory_info", "cpu_percent"]):
        try:
            info = proc.info
            processes.append({
                "pid": info["pid"],
                "name": info.get("name") or "Unknown",
                "memory": info["memory_info"].rss if info.get("memory_info") else 0,
                "cpu": float(info.get("cpu_percent") or 0.0),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    processes.sort(key=lambda item: item["memory"], reverse=True)
    return {
        "platform": platform.platform(),
        "cpu_percent": psutil.cpu_percent(interval=None),
        "cpu_count": psutil.cpu_count(logical=True) or 0,
        "ram_percent": float(memory.percent),
        "ram_used": int(memory.used),
        "ram_total": int(memory.total),
        "disk_percent": float(disk.percent),
        "disk_used": int(disk.used),
        "disk_total": int(disk.total),
        "temperature": _safe_temperature(),
        "gpu": _gpu_stats(),
        "processes": processes[:30],
    }
