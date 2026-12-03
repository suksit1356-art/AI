# AI Notebook Resource Optimizer

โปรแกรมต้นแบบสำหรับ Windows 11 ตรวจสอบและช่วยจัดสรรทรัพยากร Notebook สำหรับเล่นเกมและทำงานทั่วไป

## รุ่นต้นแบบ (MVP)
- Dashboard แสดง CPU, RAM, Disk และรายการ Process แบบเรียลไทม์
- วิเคราะห์คอขวดเบื้องต้นด้วยกฎที่อธิบายได้ (Explainable Rules)
- โปรไฟล์ Gaming, Performance, Balanced, Power Saving และ Smart AI
- โหมดแนะนำและโหมดปรับอัตโนมัติแบบจำกัดขอบเขต
- การเปลี่ยน Priority ทำเฉพาะ Process ที่ผู้ใช้เลือก และมีคำสั่งคืนค่า
- ไม่ปิด Process, ไม่แก้ Registry, ไม่ Overclock และไม่ปิดระบบความปลอดภัย

## ติดตั้งบน Windows 11
ติดตั้ง Python 3.11 หรือใหม่กว่า จากนั้นเปิด PowerShell ในโฟลเดอร์นี้:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

หาก PowerShell ปฏิเสธการ Activate สามารถเรียกโดยตรงด้วย `.venv\Scripts\python.exe main.py`

## หมายเหตุ
- CPU/RAM/Disk ใช้ psutil
- GPU NVIDIA เป็นส่วนเสริมผ่าน NVML เมื่อมีไดรเวอร์และแพ็กเกจที่รองรับ
- อุณหภูมิขึ้นกับผู้ผลิตและเซนเซอร์ที่เปิดให้ระบบเข้าถึงได้ จึงอาจแสดงว่าไม่รองรับ
- การปรับ Priority ต้องเลือก Process และกดยืนยันทุกครั้งในรุ่นนี้
- Smart AI ใน MVP เป็นระบบวิเคราะห์ตามกฎ ไม่ได้อ้างว่าเป็นโมเดล Machine Learning

## โครงสร้าง
- `main.py` จุดเริ่มโปรแกรม
- `optimizer/monitor.py` อ่านสถานะระบบ
- `optimizer/engine.py` วิเคราะห์และสร้างคำแนะนำ
- `optimizer/actions.py` เปลี่ยน/คืนค่า Priority อย่างปลอดภัย
- `optimizer/ui.py` หน้าต่าง Dashboard

## ทดสอบ
```powershell
python -m unittest discover -s tests -v
```
