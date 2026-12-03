from __future__ import annotations

import os

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .actions import restore_normal_priority, set_process_priority
from .engine import PROFILES, analyze
from .monitor import collect_snapshot


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("AI Notebook Resource Optimizer")
        self.resize(1000, 720)
        self.snapshot: dict = {}

        root = QWidget()
        layout = QVBoxLayout(root)
        self.setCentralWidget(root)

        heading = QLabel("AI Notebook Resource Optimizer")
        heading.setStyleSheet("font-size: 22px; font-weight: 700;")
        layout.addWidget(heading)

        self.profile = QComboBox()
        self.profile.addItems(PROFILES.keys())
        layout.addWidget(QLabel("โปรไฟล์การใช้งาน"))
        layout.addWidget(self.profile)

        self.metrics = QLabel("กำลังอ่านข้อมูลเครื่อง...")
        self.metrics.setStyleSheet("font-size: 15px; padding: 10px;")
        layout.addWidget(self.metrics)

        layout.addWidget(QLabel("คำแนะนำจากระบบวิเคราะห์"))
        self.advice = QLabel("รอข้อมูล...")
        self.advice.setWordWrap(True)
        layout.addWidget(self.advice)

        layout.addWidget(QLabel("Process ที่ใช้ทรัพยากรสูง"))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["PID", "ชื่อโปรแกรม", "CPU %", "RAM MB"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        buttons = QHBoxLayout()
        self.priority = QComboBox()
        self.priority.addItems(["Above normal", "Normal"])
        apply_button = QPushButton("ปรับ Priority ของ Process ที่เลือก")
        restore_button = QPushButton("คืนค่า Normal")
        apply_button.clicked.connect(lambda: self.change_priority(self.priority.currentText()))
        restore_button.clicked.connect(lambda: self.change_priority("Normal"))
        buttons.addWidget(self.priority)
        buttons.addWidget(apply_button)
        buttons.addWidget(restore_button)
        layout.addLayout(buttons)

        note = QLabel("ความปลอดภัย: โปรแกรมไม่ปิด Process ไม่แก้ Registry และไม่เปลี่ยนการตั้งค่าระบบโดยอัตโนมัติ")
        note.setWordWrap(True)
        note.setStyleSheet("color: #b07020;")
        layout.addWidget(note)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(2000)
        self.refresh()

    def refresh(self) -> None:
        try:
            self.snapshot = collect_snapshot()
            s = self.snapshot
            temp = f"{s['temperature']:.0f} °C" if s["temperature"] is not None else "ไม่รองรับ"
            gpu = s["gpu"]
            gpu_text = f"{gpu.get('name', 'GPU')} {gpu.get('usage', 0):.0f}%" if gpu.get("available") else "ไม่พบข้อมูล"
            self.metrics.setText(
                f"CPU {s['cpu_percent']:.0f}%  |  RAM {s['ram_percent']:.0f}%  |  "
                f"Disk {s['disk_percent']:.0f}%  |  CPU Temp {temp}  |  GPU {gpu_text}"
            )
            recommendations = analyze(s, self.profile.currentText())
            self.advice.setText("\n\n".join(
                f"[{r.level.upper()}] {r.title}\n{r.detail}" for r in recommendations
            ))

            rows = s["processes"]
            self.table.setRowCount(len(rows))
            for row, proc in enumerate(rows):
                values = [
                    str(proc["pid"]), proc["name"], f"{proc['cpu']:.1f}",
                    f"{proc['memory'] / (1024 * 1024):.1f}",
                ]
                for col, value in enumerate(values):
                    self.table.setItem(row, col, QTableWidgetItem(value))
        except Exception as exc:
            self.metrics.setText(f"อ่านข้อมูลไม่สำเร็จ: {exc}")

    def change_priority(self, priority: str) -> None:
        if os.name != "nt":
            QMessageBox.warning(self, "ไม่รองรับ", "การปรับ Priority ใช้ได้เฉพาะ Windows")
            return
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "เลือก Process", "กรุณาเลือก Process ในตารางก่อน")
            return
        pid_item = self.table.item(row, 0)
        name_item = self.table.item(row, 1)
        if pid_item is None or name_item is None:
            return
        pid, name = int(pid_item.text()), name_item.text()
        answer = QMessageBox.question(
            self, "ยืนยันการเปลี่ยน Priority",
            f"ต้องการตั้ง {name} (PID {pid}) เป็น {priority} หรือไม่?\n"
            "ควรทำเฉพาะเกมหรือโปรแกรมที่คุณรู้จักเท่านั้น",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            actual_name = set_process_priority(pid, priority)
            QMessageBox.information(self, "สำเร็จ", f"ตั้ง Priority ของ {actual_name} เป็น {priority} แล้ว")
        except (OSError, psutil.Error, ValueError) as exc:
            QMessageBox.warning(self, "ทำรายการไม่ได้", str(exc))


# Imported here to keep the action module focused.
import psutil
