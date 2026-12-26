# Battery Tray

แสดง % แบตเตอรี่ของเมาส์ / คีย์บอร์ด / หูฟังไร้สาย เป็นไอคอนข้างนาฬิกาบน Windows

*Shows wireless mouse / keyboard / headset battery % next to the Windows clock. English UI included — [download the latest release](../../releases/latest).*

![tray](docs/tray.png)

- ตัวเลขใหญ่ = % แบต, แถบล่าง = ระดับแบต (เขียว / ส้ม ≤40% / แดง ≤20%)
- สายฟ้าสีเหลือง = กำลังชาร์จ · ตัวเลขสีเทา = ค่าล่าสุด (อุปกรณ์หลับอยู่)
- รองรับ taskbar ทั้ง**ธีมมืดและธีมสว่าง** (สลับสีตัวเลขให้เองตามธีมของ Windows)
- **ประมาณเวลาที่เหลือ** เช่น "เหลือ ~2 วัน" จากอัตราการลดของแบตตั้งแต่ชาร์จครั้งล่าสุด (ขึ้นหลังมีข้อมูล ≥2 ชม. และแบตลด ≥3%)
- แจ้งเตือนเมื่อแบตต่ำ และเมื่อ**ชาร์จเต็ม** (อุปกรณ์ที่บอกสถานะการชาร์จ)
- **อัปเดตอัตโนมัติ:** เช็คเวอร์ชันใหม่ทุกครั้งที่เปิดแอปและทุก 6 ชม. (หรือคลิกขวา → *เช็คอัปเดต*) → คลิกขวา → *อัปเดตเป็น vX ตอนนี้* (โหลด ติดตั้ง แล้วเปิดใหม่ให้เอง การตั้งค่ายังอยู่ครบ)
- คลิกไอคอน = แผงแสดงแบตทุกอุปกรณ์ · คลิกขวา = ตั้งค่า, รีเฟรช, ค้นหาอุปกรณ์ใหม่, ออก
- **สแกนอุปกรณ์:** คลิกขวา → *สแกนอุปกรณ์...* (หรือปุ่มในหน้าตั้งค่า) → ดูอุปกรณ์ HID ทุกตัวในเครื่องว่าอ่านแบตได้ / เจอแต่อ่านไม่ได้ / ยังไม่รองรับ แล้วกด *ส่งผลสแกน* เพื่อช่วยเพิ่มรองรับ
- **รายงานปัญหา / แจ้งอุปกรณ์:** คลิกขวาที่ไอคอน → เปิดฟอร์มบน GitHub ที่กรอกเวอร์ชันและรายชื่ออุปกรณ์ไว้ให้แล้ว (ถ้ามี `error.log` แอปจะเปิดโฟลเดอร์ให้ลากแนบ)

## ติดตั้ง (ง่ายสุด — ไม่ต้องมี Python)

1. ดาวน์โหลด **BatteryTray.exe** จากหน้า [Releases](../../releases/latest)
2. ดับเบิลคลิก — แอป**ติดตั้งตัวเอง**ไว้ที่ `%LOCALAPPDATA%\BatteryTray` และตั้งให้เปิดพร้อม Windows ให้เลย (ลบไฟล์ที่ดาวน์โหลดมาทิ้งได้)
3. หน้าตั้งค่าจะเปิดขึ้นเองครั้งแรก — ตั้งชื่ออุปกรณ์/การแจ้งเตือนได้ตามชอบ

Windows SmartScreen อาจเตือนเพราะไฟล์ไม่มีลายเซ็น — กด *More info → Run anyway*

ถ้าไอคอนไปอยู่ใต้ลูกศร `^` ให้ลากออกมาวางบน taskbar หรือเปิด
Settings → Personalization → Taskbar → Other system tray icons → เปิด **BatteryTray**

### ติดตั้งจากซอร์ส

ติดตั้ง [Python 3](https://www.python.org/downloads/) → ดาวน์โหลด repo → ดับเบิลคลิก `Install.bat`
(เลิกใช้: `Uninstall.bat`, สร้าง exe เอง: `build.bat`)

## หน้าตั้งค่า

<img src="docs/flyout.png" alt="แผงแบตข้างนาฬิกา" width="280"> <img src="docs/settings.png" alt="หน้าตั้งค่า" width="380"> <img src="docs/history.png" alt="กราฟประวัติแบต" width="420">

- **คลิกไอคอน** → แผงเล็กข้างนาฬิกาแสดง % ทุกอุปกรณ์ คลิกที่อื่นแล้วปิดเอง
- ภาษาไทย / English (เลือกเองหรือให้ตรวจจากเครื่อง)
- เปิด/ปิดไอคอนของแต่ละอุปกรณ์ และตั้งชื่อเรียกเอง
- กด **ประวัติ ↗** ที่การ์ดอุปกรณ์ → กราฟ % แบตย้อนหลังสูงสุด 7 วัน (จุดเหลือง = ช่วงชาร์จ)
- เปิดพร้อม Windows
- แจ้งเตือนเมื่อชาร์จเต็ม (เปิด/ปิดได้)
- อัปเดตค่าทุก 30 วินาที / 1 / 5 / 15 นาที
- แจ้งเตือนเมื่อแบต ≤ 10% / 20% / 30% หรือปิดแจ้งเตือน
- เลือกธีมได้ 5 แบบ: **Vibrancy** (กระจกฝ้าแบบ macOS), **Liquid** (Liquid Glass แบบ Apple), **Minimal** (เทาเรียบ), **Classic** (ธีมมืดเดิม), **Christmas** (ค่าเริ่มต้น — เขียว-แดง-ทอง มีสายไฟกะพริบ หิมะเกาะการ์ด และหิมะตกทั้งจอระหว่างเปิดหน้าตั้งค่าช่วงธันวาคม–มกราคม ปิดได้)
  — บน Windows 11 พื้นหลังเป็นกระจกโปร่งแสง (Windows 10 เป็นพื้นทึบ)

<img src="docs/themes.png" alt="ธีม Vibrancy, Liquid, Minimal, Classic" width="800">

## อุปกรณ์ที่รองรับ

| ยี่ห้อ / ชนิด | วิธีอ่าน | สถานะ |
|---|---|---|
| เมาส์ดองเกิล 2.4G Compx/ATK (VID `3554`, `373B`) — VXE, ATK ฯลฯ | โปรโตคอลที่ ATK HUB ใช้ (ถอดจาก USB capture) | ✅ VXE R1 (`3554:f58e`), VXE R1 S (`373b:10c9`, [#2](../../issues/2)) |
| คีย์บอร์ดดองเกิล Compx (VID `3554`) — AULA ฯลฯ | โปรโตคอล AULA จาก [womier-l65-linux](https://github.com/deepan-alve/womier-l65-linux) | ✅ ทดสอบกับ Aula |
| คีย์บอร์ด **Valkyrie** VK75 / VK87 / VK99 (`05ac:024f`, `0c45:fefe`) | คำสั่ง `20 01` บนช่อง raw HID `0xFF60` จากไดรเวอร์ทางการ VK75 | ✅ ยืนยันจากผู้ใช้แล้ว ([#2](../../issues/2)) |
| **Razer** เมาส์ / คีย์บอร์ดไร้สาย (`1532:*`) | feature report class `0x07` (โปรโตคอลจาก [openrazer](https://github.com/openrazer/openrazer)) | 🧪 ยังไม่ได้ทดสอบกับของจริง |
| **SteelSeries** Rival 3 Wireless, Rival 650, Aerox 3/5/9, Prime Wireless | คำสั่ง `AA 01` / `92` / `D2` (จาก [rivalcfg](https://github.com/flozz/rivalcfg)) | 🧪 ยังไม่ได้ทดสอบกับของจริง |
| **Logitech** เมาส์ / คีย์บอร์ด / หูฟัง — Unifying, Bolt, Lightspeed, สาย | HID++ 2.0 (feature 0x1004 / 0x1000 / 0x1001) | 🧪 ยังไม่ได้ทดสอบกับของจริง |
| **หูฟัง SteelSeries, Corsair, HyperX, Logitech, Roccat ฯลฯ** | [HeadsetControl](https://github.com/Sapd/HeadsetControl) — วาง `headsetcontrol.exe` ไว้ข้างโปรแกรม | 🧪 ยังไม่ได้ทดสอบกับของจริง |
| อุปกรณ์ **Bluetooth** ทุกยี่ห้อที่ Windows รู้ค่าแบต | `DEVPKEY_Bluetooth_Battery` ของ Windows | 🧪 ยังไม่ได้ทดสอบกับของจริง |

รายชื่อหูฟังที่ HeadsetControl รองรับ: [ดูที่นี่](https://github.com/Sapd/HeadsetControl#supported-headsets)

**ยังไม่รองรับ:** Razer, อุปกรณ์ที่ดองเกิลไม่ส่งค่าแบตมาให้คอม (เช่น หูฟัง SIGNO WP-601 `040b:0897`)

**ช่วยทดสอบหน่อย!** ถ้าใช้กับยี่ห้อ/รุ่นที่ขึ้น 🧪 แล้วได้ผลยังไง (ใช้ได้หรือไม่ได้) คลิกขวาที่ไอคอน → **รายงานปัญหา / แจ้งอุปกรณ์** หรือ [กรอกฟอร์มตรงนี้](../../issues/new?template=device-report.yml)

### เพิ่มยี่ห้อใหม่

1. ติดตั้ง Wireshark + USBPcap
2. อัด USB ตอนโปรแกรมของยี่ห้อนั้นกำลังแสดง % แบต
3. หาคำสั่งที่ส่งออก (`URB_CONTROL out` / SET_REPORT) และคำตอบที่มีตัวเลขตรงกับ % ที่โปรแกรมแสดง
4. สร้างไฟล์ใหม่ใน `batterytray/devices/` ที่มีฟังก์ชัน `*_devices()` คืนรายการ `{key, kind, name, read}` แล้วเพิ่มลงใน `discover()` ของ `batterytray/devices/__init__.py`
5. เพิ่มการทดสอบด้วยคำตอบจริงที่อัดได้ใน `batterytray/selftest.py`

### โครงสร้างโค้ด

| ไฟล์ | หน้าที่ |
|---|---|
| `battery_monitor.py` | จุดเริ่มโปรแกรม (`--test` = รันชุดทดสอบ) |
| `batterytray/devices/` | อ่านแบตแต่ละแหล่ง: `compx`, `logitech`, `headsetcontrol`, `bluetooth`, `nobattery` |
| `batterytray/app.py` | แอป tray: อ่านค่าเป็นรอบ, ไอคอน, แจ้งเตือน, เมนู |
| `batterytray/settings_ui.py` | หน้าตั้งค่า + กราฟประวัติ |
| `batterytray/icons.py` · `history.py` | วาดไอคอน · ประวัติแบต/ประมาณเวลาที่เหลือ |
| `batterytray/updater.py` · `system.py` | อัปเดตตัวเอง · ติดตั้ง/Startup/กันเปิดซ้ำ |
| `batterytray/report.py` | ลิงก์รายงานปัญหา |
| `batterytray/config.py` | ค่าคงที่, cache, error log |

## ออก Release (สำหรับผู้ดูแล)

GitHub Actions ([build.yml](.github/workflows/build.yml)) จะทดสอบและ build exe ให้ทุกครั้งที่ push ขึ้น `main`
ส่วนการออกเวอร์ชันใหม่:

1. แก้ `VERSION` ใน `batterytray/config.py` เช่น `1.8.0`
2. (ไม่บังคับ) เขียนบันทึกการเปลี่ยนแปลงที่ `.github/release-notes/v1.8.0.md` — ถ้าไม่มี GitHub จะสร้างจากรายการ commit ให้
3. `git commit` → `git tag v1.8.0` → `git push origin main v1.8.0`

Actions จะเช็คว่า tag ตรงกับ `VERSION` → ทดสอบ → build → สร้าง Release แนบ `BatteryTray.exe` ให้เอง
แล้วผู้ใช้ทุกคนจะได้แจ้งเตือนอัปเดตภายใน 6 ชม.

## ทดสอบ

```
py battery_monitor.py --test
```

ตรวจเฟรมของทุกโปรโตคอลกับคำตอบจริง/จำลอง แล้วพิมพ์ค่าแบตของอุปกรณ์ที่เสียบอยู่

## License

MIT

โลโก้ยี่ห้อ (Logitech G, Bluetooth) จาก [homarr-labs/dashboard-icons](https://github.com/homarr-labs/dashboard-icons) — Apache-2.0
