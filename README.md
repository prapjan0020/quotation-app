# โปรแกรมทำใบเสนอราคา

เว็บแอป (PWA) ทำใบเสนอราคาภาษาไทย ติดตั้งลงมือถือหรือคอมได้ ใช้ได้แม้ไม่มีอินเทอร์เน็ต

- คำนวณส่วนลด VAT 7% หัก ณ ที่จ่าย และจำนวนเงินตัวอักษรภาษาไทย
- คลังสินค้า/บริการ (งานไฟฟ้า กล้องวงจรปิด) พร้อมส่งออก/นำเข้า CSV
- โลโก้ช่างไฟพร้อมชื่อร้าน
- ดาวน์โหลด PDF และเปิด PDF กลับมาแก้ไขได้

ข้อมูลทั้งหมดเก็บในเบราว์เซอร์ของแต่ละเครื่อง ไม่ส่งขึ้นเซิร์ฟเวอร์

## ติดตั้งบนเครื่อง NUC (เซิร์ฟเวอร์ในร้าน)

เมื่อเปิดแอปจาก NUC ทุกเครื่องในวง Wi-Fi เดียวกันจะเห็นใบที่บันทึกและคลังสินค้าชุดเดียวกัน ข้อมูลเก็บที่โฟลเดอร์ `data/` บน NUC

### แบบ Docker (แนะนำ)
```bash
git clone https://github.com/prapjan0020/quotation-app.git
cd quotation-app
nano docker-compose.yml      # เปลี่ยน APP_PIN เป็นรหัสของคุณ อย่างน้อย 6 หลัก
docker compose up -d
```

### แบบไม่มี Docker (Ubuntu / Debian)
```bash
sudo git clone https://github.com/prapjan0020/quotation-app.git /opt/quotation-app
sudo mkdir -p /opt/quotation-app/data && sudo chown nobody:nogroup /opt/quotation-app/data
sudo nano /opt/quotation-app/quotation-app.service   # เปลี่ยน APP_PIN
sudo cp /opt/quotation-app/quotation-app.service /etc/systemd/system/
sudo systemctl enable --now quotation-app
```

### Windows
ติดตั้ง Python 3 แล้วดับเบิลคลิก `server.py` หรือรัน `python server.py`

### เปิดใช้
- หา IP ของ NUC: `hostname -I` (เช่น 192.168.1.50)
- เปิด `http://192.168.1.50:8080` ในไอแพด มือถือ หรือคอม แล้วใส่ PIN ครั้งแรก
- อัปเดตเวอร์ชันใหม่: `git pull` แล้ว `docker compose up -d --build` (หรือ `sudo systemctl restart quotation-app`)
- สำรองข้อมูล: คัดลอกโฟลเดอร์ `data/`

## ใช้งานจากนอกร้านผ่าน Cloudflare Tunnel

ได้ลิงก์ https ของคุณเอง (เช่น `https://quote.โดเมนของคุณ`) ใช้ได้ทุกที่ และติดตั้งเป็นแอปที่ใช้ตอนไม่มีเน็ตได้

**ถ้า NUC มี cloudflared อยู่แล้ว**
1. เข้า Cloudflare Zero Trust → Networks → Tunnels → เลือก tunnel ของ NUC → Public Hostname → Add
2. Subdomain: `quote` · Domain: โดเมนของคุณ · Service: `HTTP` `localhost:8080`
3. Save แล้วเปิด `https://quote.โดเมนของคุณ`

**ถ้ายังไม่มี cloudflared**
1. Zero Trust → Networks → Tunnels → Create a tunnel → Cloudflared → ตั้งชื่อ → คัดลอก token
2. บน NUC: สร้างไฟล์ `.env` ในโฟลเดอร์นี้ ใส่ `TUNNEL_TOKEN=token ที่คัดลอกมา`
3. เปิดส่วน `cloudflared:` ใน `docker-compose.yml` (ลบ # หน้าบรรทัด) แล้ว `docker compose up -d`
4. ใน Public Hostname ใส่ Service: `HTTP` `quotation:8080`

**ความปลอดภัย (แนะนำ)** เปิด Cloudflare Access ให้ลิงก์นี้ (Zero Trust → Access → Applications → Self-hosted) อนุญาตเฉพาะอีเมลของคุณ เซิร์ฟเวอร์ยังมี PIN อีกชั้น และล็อก 15 นาทีเมื่อใส่ PIN ผิด 10 ครั้ง
