from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Recommendation:
    level: str
    title: str
    detail: str


PROFILES = {
    "Smart AI": "วิเคราะห์สถานะแล้วเลือกคำแนะนำที่เหมาะสม",
    "Gaming": "เน้นเกมที่ผู้ใช้เลือก โดยไม่ปิดโปรแกรมระบบ",
    "Performance": "เหมาะกับงาน Render, Compile และงานหนัก",
    "Balanced": "รักษาสมดุลระหว่างประสิทธิภาพและการใช้พลังงาน",
    "Power Saving": "ลดภาระงานที่ไม่จำเป็นเพื่อประหยัดพลังงาน",
}


def analyze(snapshot: dict, profile: str) -> list[Recommendation]:
    """Explainable baseline rules; recommendations never change settings."""
    results: list[Recommendation] = []
    cpu = snapshot.get("cpu_percent", 0)
    ram = snapshot.get("ram_percent", 0)
    disk = snapshot.get("disk_percent", 0)
    temp = snapshot.get("temperature")

    if ram >= 90:
        results.append(Recommendation("warning", "RAM ใกล้เต็ม",
            "ตรวจสอบโปรแกรมที่ใช้หน่วยความจำสูงและปิดเฉพาะงานที่คุณไม่ต้องใช้"))
    elif ram >= 80:
        results.append(Recommendation("info", "RAM เริ่มมีภาระสูง",
            "ตรวจสอบรายการ Process ก่อนเปิดเกมหรือโปรแกรมขนาดใหญ่"))

    if cpu >= 90:
        results.append(Recommendation("warning", "CPU ทำงานหนัก",
            "ตรวจสอบ Process ที่ใช้ CPU สูง อาจมีงานเบื้องหลังแย่งทรัพยากร"))
    if disk >= 95:
        results.append(Recommendation("warning", "พื้นที่ดิสก์เหลือน้อย",
            "พื้นที่ว่างต่ำมาก ควรตรวจสอบไฟล์ที่ไม่จำเป็นก่อนติดตั้งเกมหรืออัปเดต"))

    if temp is not None and temp >= 90:
        results.append(Recommendation("warning", "อุณหภูมิสูง",
            "ลดภาระงานและตรวจสอบช่องระบายอากาศ ห้ามปิดระบบป้องกันความร้อน"))

    gpu = snapshot.get("gpu", {})
    if not gpu.get("available"):
        results.append(Recommendation("info", "ยังอ่านข้อมูล GPU ไม่ได้",
            "การอ่าน GPU NVIDIA ต้องมีไดรเวอร์และ NVML ที่รองรับ; GPU ยี่ห้ออื่นยังไม่รองรับในรุ่นต้นแบบ"))
    elif gpu.get("temperature") is not None and gpu["temperature"] >= 88:
        results.append(Recommendation("warning", "GPU อุณหภูมิสูง",
            "ลดภาระกราฟิกและตรวจสอบระบบระบายความร้อน"))

    if profile == "Gaming":
        results.append(Recommendation("tip", "โปรไฟล์ Gaming",
            "เลือก Process ของเกมในตารางแล้วใช้ปุ่มปรับ Priority เมื่อแน่ใจว่าเป็นเกมจริง"))
    elif profile == "Power Saving":
        results.append(Recommendation("tip", "โปรไฟล์ประหยัดพลังงาน",
            "ใช้โหมดประหยัดพลังงานของ Windows เมื่อใช้งานด้วยแบตเตอรี่"))
    elif profile == "Performance":
        results.append(Recommendation("tip", "โปรไฟล์ Performance",
            "เสียบอะแดปเตอร์และเลือกโหมดพลังงานที่ผู้ผลิต Notebook รองรับ"))

    if not results:
        results.append(Recommendation("ok", "ทรัพยากรอยู่ในเกณฑ์ปกติ",
            "ยังไม่พบสัญญาณคอขวดจากข้อมูลที่ตรวจสอบได้"))
    return results
