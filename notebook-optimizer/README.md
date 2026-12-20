# AI Notebook Resource Optimizer

โปรแกรมต้นแบบสำหรับ Windows 11 ตรวจสอบและช่วยจัดสรรทรัพยากร Notebook สำหรับเล่นเกมและทำงานทั่วไป

## หน้าจอหลัก: Solar Booster HUD
- เปิดโปรแกรมแล้วจะเจอหน้าจอ HUD แบบระบบสุริยะ (`optimizer/solar_booster_hud.html`)
- ไม่ได้เล่นเกม: ภาพเคลื่อนไหว 60 FPS / กำลังเล่นเกม: ภาพนิ่ง ไม่กินทรัพยากร / สลับมาดูระหว่างเล่น: 30 FPS
- ย่อหรือกด X จะซ่อนไปที่ไอคอนข้างนาฬิกา ออกจริงด้วยคลิกขวาที่ไอคอน > ออก
  - **ไม่เห็นไอคอน?** Windows 11 ซ่อนไอคอนของโปรแกรมใหม่ไว้ใต้ลูกศร **^** ข้างนาฬิกา กดลูกศรแล้วจะเจอไอคอนดวงอาทิตย์
    ถ้าอยากให้แสดงตลอด: Settings > Personalization > Taskbar > Other system tray icons แล้วเปิดของ Python
- ฟีเจอร์เดิมทั้งหมด (ตาราง Process, ปรับ/คืนค่า Priority, โปรไฟล์, คำแนะนำ) อยู่ในหน้าจอ "แดชบอร์ด" เปิดได้ 3 ทาง:
  - เมนู "เมนู" ด้านบนของหน้าต่าง HUD
  - คลิกขวาที่ไอคอนข้างนาฬิกา > "แดชบอร์ด / ปรับ Priority"
  - `python main.py --dashboard` เปิดหน้าจอเดิมอย่างเดียว เหมือนก่อนมี HUD
- รายชื่อเกมอยู่ใน `games.txt` ข้าง `main.py` (สร้างให้อัตโนมัติครั้งแรก) ใส่ชื่อไฟล์ .exe บรรทัดละเกม
- CPU/RAM เป็นค่าจริง, GPU (NVIDIA) และอุณหภูมิเป็นค่าจริงเมื่ออ่านได้ ไม่งั้นหน้าจอใช้ค่าจำลอง

### ค่ากระตุกเฟรมจริงด้วย PresentMon
1. ดาวน์โหลด `PresentMon-x.y.z-x64.exe` (ตัว Console) จากหน้า Releases ของ GameTechDev/PresentMon บน GitHub
2. วางไว้ในโฟลเดอร์ `tools` ข้าง `main.py` (สร้างโฟลเดอร์เอง) หรือตั้ง `PRESENTMON_PATH` ให้ชี้ไปที่ไฟล์
3. PresentMon ต้องมีสิทธิ์ Administrator หรือผู้ใช้ต้องอยู่ในกลุ่ม "Performance Log Users" (เพิ่มแล้วต้อง Sign out/in ใหม่)
   - วิธีง่ายสุด: เปิด PowerShell แบบ Run as administrator แล้วรัน `python main.py`

โปรแกรมจะเปิด PresentMon เฉพาะตอนเจอเกมใน `games.txt` และปิดเมื่อเกมปิด
ค่าที่ส่งเข้า HUD = เวลาเฟรมที่แย่ที่สุดใน 1 วินาทีล่าสุด ÷ เวลาเฟรมปกติ (มัธยฐาน 5 วินาที) เช่น 2.8 = ค้างนาน 2.8 เท่า
ถ้าไม่พบ PresentMon หรือรันไม่ได้ ข้อความที่ไอคอนข้างนาฬิกาจะบอกสาเหตุ และหน้าจอใช้ค่าจำลองแทน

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
- `main.py` จุดเริ่มโปรแกรม (`--dashboard` เปิดแดชบอร์ดอย่างเดียว)
- `optimizer/monitor.py` อ่านสถานะระบบ
- `optimizer/engine.py` วิเคราะห์และสร้างคำแนะนำ
- `optimizer/actions.py` เปลี่ยน/คืนค่า Priority อย่างปลอดภัย
- `optimizer/solar_booster_hud.html` หน้าตา HUD
- `optimizer/presentmon.py` อ่านเวลาเฟรมจาก PresentMon
- `optimizer/ui.py` หน้าต่างทั้งหมด: HUD หลัก (ไอคอนข้างนาฬิกา, ตรวจจับเกม) และ Dashboard / ปรับ Priority

## ทดสอบ
```powershell
python -m unittest discover -s tests -v
```
