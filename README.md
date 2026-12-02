# ระบบสมาชิกภาษาไทย

REST API สำหรับสมัครสมาชิกและเข้าสู่ระบบ สร้างด้วย Node.js 20+, TypeScript, Express และ PostgreSQL

## เตรียมใช้งาน

1. ติดตั้ง Node.js 20+ และ PostgreSQL
2. ติดตั้งแพ็กเกจ: `npm install`
3. คัดลอก `.env.example` เป็น `.env` แล้วตั้ง `DATABASE_URL` และ `JWT_ACCESS_SECRET` เป็นค่าสุ่มเฉพาะของคุณ (อย่างน้อย 32 ตัวอักษร)
4. สร้างฐานข้อมูล PostgreSQL ชื่อ `ai_auth` หรือแก้ชื่อใน `DATABASE_URL`
5. รัน migration: `npm run db:migrate`
6. ตรวจ TypeScript และ build: `npm run typecheck` และ `npm run build`
7. เริ่มเซิร์ฟเวอร์: `npm run dev`

อย่า commit ไฟล์ `.env` หรือเผยแพร่ secrets

## API

- `GET /health` — ตรวจสอบ API และการเชื่อมต่อฐานข้อมูล
- `POST /api/auth/register` — สมัครสมาชิก; JSON: `{"email":"user@example.com","password":"a-long-password-123"}`
- `POST /api/auth/login` — เข้าสู่ระบบและรับ access token กับ refresh token
- `POST /api/auth/refresh` — หมุน refresh token; JSON: `{"refreshToken":"..."}`
- `POST /api/auth/logout` — เพิกถอน refresh token; JSON: `{"refreshToken":"..."}`
- `GET /api/auth/me` — ข้อมูลบัญชีปัจจุบัน; ส่ง `Authorization: Bearer <accessToken>`

## ความปลอดภัยและข้อจำกัด

- รหัสผ่านถูกแฮชด้วย bcrypt 12 รอบ และเก็บใน PostgreSQL
- Access token มีอายุสั้นตาม `JWT_ACCESS_EXPIRES_IN` (ค่าเริ่มต้น 15 นาที)
- Refresh token สุ่มด้วย cryptographic random bytes; ฐานข้อมูลเก็บเฉพาะ SHA-256 hash และทุกครั้งที่ refresh จะเพิกถอน token เดิม
- สมัคร/เข้าสู่ระบบ/refresh/logout ถูกจำกัดคำขอต่อ IP ด้วย in-memory rate limiter (การ deploy หลาย instance ควรเปลี่ยนเป็น Redis-backed limiter)
- ตั้งค่า TLS ของ PostgreSQL ตามผู้ให้บริการของคุณ; อย่าตั้ง `DATABASE_SSL=true` หากใบรับรองไม่สามารถตรวจสอบได้
- ควรเก็บ refresh token ฝั่ง client อย่างปลอดภัย และใช้ HTTPS ใน production

ก่อนนำขึ้น production ให้ตั้งค่า PostgreSQL, secrets, HTTPS และทดสอบ flow กับฐานข้อมูลจริง
