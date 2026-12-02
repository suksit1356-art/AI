# ระบบสมาชิกภาษาไทย

REST API สำหรับสมัครสมาชิกและเข้าสู่ระบบ สร้างด้วย Node.js 24+, TypeScript, Express และ PostgreSQL

## เริ่มใน GitHub Codespaces

เปิด repository แล้วเลือก **Code → Codespaces → Create codespace**. Dev Container จะเตรียม Node.js 24 และ PostgreSQL ให้ จากนั้นรัน `npm ci` และ migration ให้อัตโนมัติเมื่อสร้าง container ครั้งแรก

ใน Terminal ของ Codespaces ให้เริ่ม API:

```bash
npm run dev
```

Codespaces จะ forward port 3000 ให้เปิด URL ของพอร์ตในแท็บเบราว์เซอร์ได้

## เริ่มในเครื่องด้วย Docker

1. ติดตั้ง Node.js 24+ และ Docker Compose
2. เริ่ม PostgreSQL: `docker compose up -d db`
3. ติดตั้งแพ็กเกจ: `npm ci`
4. คัดลอก `.env.example` เป็น `.env` แล้วตั้ง `DATABASE_URL` และ `JWT_ACCESS_SECRET` เป็นค่าของคุณ (secret ยาวอย่างน้อย 32 ตัวอักษร)
5. สร้างตาราง: `npm run db:migrate`
6. เริ่ม API: `npm run dev`

ค่าเริ่มต้นใน compose สำหรับฐานข้อมูลมีไว้ใช้พัฒนาบนเครื่องเท่านั้น ห้ามนำรหัสผ่านหรือ secret ตัวอย่างไปใช้บน production

## ตรวจสอบ

```bash
npm test
npm run typecheck
npm run typecheck:test
npm run build
```

ชุดทดสอบ API ต้องมี PostgreSQL ให้เชื่อมต่อ โดยเริ่มฐานข้อมูลด้วย `docker compose up -d db` และตั้ง `DATABASE_URL` ใน `.env` ก่อนรัน

## API

- `GET /health` — ตรวจสอบ API และการเชื่อมต่อฐานข้อมูล
- `POST /api/auth/register` — สมัครสมาชิก; JSON: `{"email":"user@example.com","password":"a-long-password-123"}`
- `POST /api/auth/login` — เข้าสู่ระบบและรับ access token กับ refresh token
- `POST /api/auth/refresh` — หมุน refresh token; JSON: `{"refreshToken":"..."}`
- `POST /api/auth/logout` — เพิกถอน refresh token; JSON: `{"refreshToken":"..."}`
- `GET /api/auth/me` — ข้อมูลบัญชีปัจจุบัน; ส่ง `Authorization: Bearer <accessToken>`

## ตั้งค่า

- `DATABASE_SSL=true` เปิด TLS พร้อมตรวจใบรับรองของ PostgreSQL
- `TRUST_PROXY_HOPS` เริ่มต้นเป็น 0; ตั้งเป็นจำนวน proxy ที่เชื่อถือได้จริง เช่น 1 เมื่อมี proxy หนึ่งชั้น อย่าตั้งให้เชื่อ `X-Forwarded-For` จากทุกแหล่ง
- `JWT_ACCESS_SECRET` ต้องยาวอย่างน้อย 32 ตัวอักษร
- อย่า commit ไฟล์ `.env` หรือเผยแพร่ secrets

## ความปลอดภัยและข้อจำกัด

- รหัสผ่านถูกแฮชด้วย bcrypt 12 รอบและเก็บใน PostgreSQL
- Access token มีอายุสั้นตาม `JWT_ACCESS_EXPIRES_IN` (ค่าเริ่มต้น 15 นาที)
- Refresh token ใช้ cryptographic random bytes; ฐานข้อมูลเก็บเฉพาะ SHA-256 hash และ refresh จะเพิกถอน token เดิม
- เส้นทาง auth จำกัด 20 คำขอต่อ 15 นาทีต่อ IP โดยใช้ in-memory limiter; deployment หลาย instance ควรใช้ Redis-backed limiter
- ควรเก็บ refresh token ฝั่ง client อย่างปลอดภัยและใช้ HTTPS ใน production
