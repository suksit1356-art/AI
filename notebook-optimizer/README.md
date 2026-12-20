# AI Notebook Resource Optimizer

โปรแกรมต้นแบบสำหรับ Windows 11 ตรวจสอบและช่วยจัดสรรทรัพยากร Notebook สำหรับเล่นเกมและทำงานทั่วไป

## หน้าจอหลัก: Solar Booster HUD
- เปิดโปรแกรมแล้วจะเจอหน้าจอ HUD แบบระบบสุริยะ (`optimizer/solar_booster_hud.html`)
- ไม่ได้เล่นเกม: ภาพเคลื่อนไหว 60 FPS / กำลังเล่นเกม: ภาพนิ่ง ไม่กินทรัพยากร / สลับมาดูระหว่างเล่น: 30 FPS
- ย่อหรือกด X จะซ่อนไปที่ไอคอนข้างนาฬิกา ออกจริงด้วยคลิกขวาที่ไอคอน > ออก
- คลิกขวาที่ไอคอน > "แดชบอร์ด / ปรับ Priority" เพื่อเปิดหน้าจอตาราง Process เดิม
- รายชื่อเกมอยู่ใน `games.txt` ข้าง `main.py` (สร้างให้อัตโนมัติครั้งแรก) ใส่ชื่อไฟล์ .exe บรรทัดละเกม
- CPU/RAM เป็นค่าจริง, GPU (NVIDIA) และอุณหภูมิเป็นค่าจริงเมื่ออ่านได้ ไม่งั้นหน้าจอใช้ค่าจำลอง, ค่ากระตุกเฟรมยังเป็นค่าจำลองจนกว่าจะต่อ PresentMon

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
- `optimizer/booster_hud.py` หน้าต่าง HUD หลัก + ไอคอนข้างนาฬิกา + ตรวจจับเกม
- `optimizer/solar_booster_hud.html` หน้าตา HUD
- `optimizer/ui.py` หน้าต่าง Dashboard / ปรับ Priority

## ทดสอบ
```powershell
python -m unittest discover -s tests -v
```
