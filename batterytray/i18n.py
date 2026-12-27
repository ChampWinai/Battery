"""ภาษาของ UI: ไทยถ้า Windows เป็นภาษาไทย ไม่งั้นอังกฤษ — ข้อความไทยในโค้ดคือ key, t("...") คืนคำแปล
เพิ่มข้อความใหม่ต้องเพิ่มใน EN ด้วย (selftest ตรวจให้)"""


THAI = 0x1E  # primary language id


def detect():
    """ไทยถ้า Windows, ภูมิภาค หรือคีย์บอร์ดเป็นไทย — คนไทยจำนวนมากใช้ Windows ภาษาอังกฤษ"""
    try:
        import ctypes
        k32, u32 = ctypes.windll.kernel32, ctypes.windll.user32
        ids = [k32.GetUserDefaultUILanguage(), k32.GetUserDefaultLCID()]
        n = u32.GetKeyboardLayoutList(0, None)
        layouts = (ctypes.c_void_p * n)()
        u32.GetKeyboardLayoutList(n, layouts)
        ids += [(h or 0) & 0xFFFF for h in layouts]
        return "th" if any(i & 0x3FF == THAI for i in ids) else "en"
    except Exception:
        return "th"


LANG = detect()


def set_language(choice):
    """choice = "auto" / "th" / "en" จากหน้าตั้งค่า"""
    global LANG
    LANG = choice if choice in ("th", "en") else detect()

EN = {
    # แจ้งเตือน / เมนู
    "Battery Tray เปิดอยู่แล้ว — ดูที่ไอคอน % ข้างนาฬิกา\n(ถ้าไม่เห็น ให้กดลูกศร ^ บนแถบงาน)":
        "Battery Tray is already running — look for the % icon next to the clock\n(if hidden, click the ^ arrow on the taskbar)",
    "ไม่พบอุปกรณ์ที่รองรับ": "No supported device found",
    "{name} ชาร์จเต็มแล้ว — ถอดสายได้เลย": "{name} is fully charged — you can unplug it",
    "ชาร์จเต็ม": "Fully charged",
    "{name} เหลือ {pct}% — ควรชาร์จ": "{name} is at {pct}% — please charge",
    "แบตใกล้หมด": "Battery low",
    "{name}: {pct}% (ค่าล่าสุด {at}, ตอนนี้หลับอยู่)": "{name}: {pct}% (last read {at}, now asleep)",
    "เช็คอัปเดตไม่ได้ — อาจไม่มีอินเทอร์เน็ต หรือ GitHub จำกัดจำนวนครั้งชั่วคราว\n\nเปิดหน้าดาวน์โหลดแทนไหม?": "Couldn't check for updates — you may be offline, or GitHub is limiting requests for now\n\nOpen the download page instead?",
    "มีเวอร์ชันใหม่ {tag} (ตอนนี้ใช้ v{version})\n\n{action}?": "Version {tag} is available (you have v{version})\n\n{action}?",
    "เช็คอัปเดต": "Check for updates",
    "ใช้เวอร์ชันล่าสุดแล้ว (v{version})": "You're on the latest version (v{version})",
    "Battery Tray {tag} พร้อมแล้ว — คลิกขวาที่ไอคอน → {action}": "Battery Tray {tag} is ready — right-click the icon → {action}",
    "มีเวอร์ชันใหม่": "Update available",
    "อัปเดตเป็น {tag} ตอนนี้": "Update to {tag} now",
    "ดาวน์โหลดเวอร์ชันใหม่ ({tag})": "Download new version ({tag})",
    "กำลังดาวน์โหลด {tag}...": "Downloading {tag}...",
    "กำลังอัปเดต": "Updating",
    "อัปเดตอัตโนมัติไม่สำเร็จ — เปิดหน้าดาวน์โหลดให้แล้ว": "Auto-update failed — opened the download page",
    "อัปเดตไม่สำเร็จ": "Update failed",
    "ดูแบตทั้งหมด": "Show all batteries",
    "ตั้งค่า...": "Settings...",
    "รีเฟรช": "Refresh",
    "สแกนอุปกรณ์...": "Scan devices...",
    "ค้นหาอุปกรณ์ใหม่": "Find new devices",
    "รายงานปัญหา / แจ้งอุปกรณ์": "Report a problem / device",
    "ปิด": "Off",
    "ออกจากโปรแกรม": "Quit",
    "ติดตั้งไว้ที่ {path} และตั้งให้เปิดพร้อม Windows แล้ว — ลบไฟล์เดิม ({file} ใน {folder}) ได้เลย":
        "Installed to {path} and set to start with Windows — you can delete the original ({file} in {folder})",
    "ติดตั้งเรียบร้อย": "Installed",
    # สถานะ
    "ยังไม่ทราบค่า": "Unknown",
    "หลับอยู่ · ค่าล่าสุด {at}": "Asleep · last read {at}",
    "⚡ กำลังชาร์จ": "⚡ Charging",
    "วิกฤต · ควรชาร์จ": "Critical · please charge",
    "ต่ำ": "Low",
    "ปกติ": "Normal",
    "{name}: หลับอยู่ (ขยับ/กดปุ่มแล้วรีเฟรช)": "{name}: asleep (move it or press a key, then refresh)",
    " กำลังชาร์จ": " charging",
    " · เหลือ {eta}": " · {eta} left",
    "เชื่อมต่ออยู่ · รุ่นนี้ไม่ส่งค่าแบต": "Connected · this model doesn't report battery",
    "● เชื่อมต่ออยู่ · รุ่นนี้ไม่ส่งค่าแบต": "● Connected · this model doesn't report battery",
    "○ ไม่ได้เสียบดองเกิล": "○ Dongle not plugged in",
    "เจอแต่ยังอ่านแบตไม่ได้ (ลองขยับ/กดปุ่มอุปกรณ์แล้วสแกนใหม่)": "Found, but couldn't read the battery (move it or press a key, then scan again)",
    "ยังไม่รองรับ — กดส่งผลสแกนเพื่อช่วยเพิ่ม": "Not supported yet — send the scan to help add it",
    "(ไม่มีชื่อ)": "(no name)",
    # เวลา
    "{n} ชม.ก่อน": "{n} h ago",
    "{n} วันก่อน": "{n} days ago",
    "ไม่ถึง 1 ชม.": "under 1 h",
    "~{n} ชม.": "~{n} h",
    "~{n} วัน": "~{n} days",
    # ชื่ออุปกรณ์
    "เมาส์": "Mouse",
    "คีย์บอร์ด": "Keyboard",
    "อุปกรณ์": "Device",
    "คีย์บอร์ด Valkyrie": "Valkyrie keyboard",
    "หูฟัง SIGNO WP-601": "SIGNO WP-601 headset",
    # หน้าตั้งค่า
    "สแกนอุปกรณ์": "Scan devices",
    "{n} อุปกรณ์": "{n} devices",
    "  ·  ต่ำสุด {pct}%": "  ·  lowest {pct}%",
    "ตอนนี้": "now",
    "ยังมีข้อมูลไม่พอ\nแอปจะเก็บค่าทุกครั้งที่ % เปลี่ยน": "Not enough data yet\nThe app records every % change",
    "อุปกรณ์ HID ทั้งหมดในเครื่อง · ส่งคำสั่งเฉพาะยี่ห้อที่รู้วิธีอ่านแบตแล้ว": "All HID devices on this PC · commands go only to brands with a known battery protocol",
    "กำลังสแกน ~15 วินาที... ขยับเมาส์และกดปุ่มคีย์บอร์ดไว้ระหว่างนี้": "Scanning ~15 s... keep moving the mouse and pressing keys",
    "ส่งผลสแกน": "Send scan",
    "สแกนใหม่": "Scan again",
    "เพิ่มลงแถบงาน": "Add to taskbar",
    "ไม่พบอุปกรณ์": "No devices found",
    "อ่านได้ {n}": "Readable {n}",
    "อ่านไม่ได้": "Unreadable",
    "ยังไม่รองรับ": "Unsupported",
    "ไม่ส่งค่าแบต": "No battery data",
    "  —  ส่งผลสแกนช่วยให้รองรับเพิ่มได้": "  —  sending the scan helps add support",
    "สแกนไม่สำเร็จ: {err}": "Scan failed: {err}",
    "ประวัติแบต — {name}": "Battery history — {name}",
    "% แบตย้อนหลัง · จุดเหลือง = กำลังชาร์จ": "Battery % history · yellow dots = charging",
    "ยังไม่พบอุปกรณ์ที่รองรับ": "No supported device found yet",
    "เสียบดองเกิล เปิดอุปกรณ์ แล้วคลิกขวาที่ไอคอน → ค้นหาอุปกรณ์ใหม่": "Plug in the dongle, turn the device on, then right-click the icon → Find new devices",
    "ประวัติ ↗": "History ↗",
    "แสดงบนแถบงาน": "Show on taskbar",
    "การตั้งค่า": "Settings",
    "30 วิ": "30 s",
    "1 นาที": "1 min",
    "5 นาที": "5 min",
    "15 นาที": "15 min",
    "เปิดพร้อม Windows": "Start with Windows",
    "เริ่มทำงานเองทุกครั้งที่เปิดเครื่อง": "Run automatically when the PC starts",
    "อัปเดตค่าทุก": "Update every",
    "ถี่ขึ้น = เห็นค่าใหม่เร็วขึ้น": "More often = fresher readings",
    "แจ้งเตือนแบตต่ำ": "Low battery alert",
    "เด้งแจ้งเตือนครั้งเดียวเมื่อแบตต่ำกว่าค่านี้": "Notify once when the battery drops below this",
    "แจ้งเตือนชาร์จเต็ม": "Fully charged alert",
    "สำหรับอุปกรณ์ที่บอกสถานะการชาร์จ": "For devices that report charging",
    "ธีม": "Theme",
    "หิมะตกทั้งจอ": "Snow across the screen",
    "เฉพาะตอนเปิดหน้านี้ · ธ.ค.–ม.ค.": "Only while this window is open · Dec–Jan",
    "กดบันทึกแล้วหน้าต่างจะเปลี่ยนตามทันที": "Applied as soon as you save",
    "ใช้หูฟัง SteelSeries / Corsair / HyperX?  ดาวน์โหลด HeadsetControl ↗": "Using a SteelSeries / Corsair / HyperX headset?  Get HeadsetControl ↗",
    "⚠ ต้องแสดงอย่างน้อย 1 อุปกรณ์ ไม่งั้นจะกลับมาเปิดหน้านี้ไม่ได้": "⚠ Show at least 1 device, or you won't be able to reopen this window",
    "บันทึก": "Save",
    "ยกเลิก": "Cancel",
    "ตั้งค่า": "Settings",
    "(ไม่พบอุปกรณ์)": "(no devices found)",
    "ภาษา": "Language",
    "อัตโนมัติ": "Auto",
    "มีผลเมื่อกดบันทึก": "Applied when you save",
    "ทุกอุปกรณ์": "All devices",
}


def t(th, **kw):
    s = EN.get(th, th) if LANG == "en" else th
    return s.format(**kw) if kw else s
