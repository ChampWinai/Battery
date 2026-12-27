"""ชุดทดสอบ: py battery_monitor.py --test"""
import ast
import re
from pathlib import Path
import json
import os
import subprocess
import sys
from batterytray.alerts import low_alert
from batterytray.config import APP_DIR, EXE_NAME, FROZEN, load_cache
from batterytray.devices import discover
from batterytray.devices.compx import kb_frame, kb_parse, mouse_frame, mouse_parse, candidate_paths
from batterytray.devices.headsetcontrol import headsetcontrol_parse
from batterytray.devices.logitech import logi_battery, volt_to_pct
from batterytray.devices import nobattery
from batterytray.devices.nobattery import nobattery_devices
from batterytray import i18n
from batterytray.devices import razer, steelseries, valkyrie
from batterytray.devices.valkyrie import PRODUCTS, battery_frame, label, parse_battery
from batterytray.history import estimate_remaining_h, fmt_remaining, fmt_span, history_points, record_history
from batterytray.icons import tooltip
from batterytray.report import device_lines, issue_url, usb_key
from batterytray.scan import build_entries, group_hid, scan_lines
from batterytray.system import acquire_single_instance, install_copy, needs_install, same_dir
from batterytray.updater import download_update, is_newer, swap_exe


def test_razer_keyboard_tx():
    """คีย์บอร์ดไร้สาย Razer (BlackWidow V3 Mini, DeathStalker V2 Pro ฯลฯ) ตอบเฉพาะ transaction id 0x9F (openrazer)"""
    class FakeKeyboard:
        def open_path(self, p): pass
        def close(self): pass

        def send_feature_report(self, data):
            self.req = bytes(data[1:])

        def get_feature_report(self, rid, n):
            r = bytearray(self.req)
            r[0] = razer.OK if r[1] == 0x9F else 5  # 5 = ไม่รองรับ
            r[9] = 204 if r[7] == razer.LEVEL else 1
            return [0] + list(r)

    real = razer.hid
    try:
        razer.hid = type("FakeHid", (), {"device": FakeKeyboard})
        got = razer.query([b"x"])
        assert got == (80, True, 0x9F), got
    finally:
        razer.hid = real


def test_aula_charging():
    """ไบต์ 6: 0x01 = ใช้แบต (capture จริง), 0x10 = เสียบสายชาร์จ"""
    got = kb_parse(bytes.fromhex("134a0100025201000000000000000000000000b3"))
    assert got == (82, False), got
    got = kb_parse(bytes.fromhex("134a0100025210000000000000000000000000c2"))
    assert got == (82, True), got


def test_mouse_over_100():
    """ค่าเกิน 100 ไม่ใช่ % แบต — ถือว่าอ่านไม่ได้"""
    got = mouse_parse(bytes.fromhex("0804000000026500104c00000000000086"))
    assert got is None, got


def test_low_alert_once():
    """แจ้งครั้งเดียวต่อการคายประจุ แม้ค่าแกว่งรอบเกณฑ์ — พร้อมแจ้งใหม่เมื่อชาร์จ หรือสูงกว่าเกณฑ์เกิน 10"""
    def run(steps):  # [(pct, charging, threshold)] → แจ้งรอบไหนบ้าง
        at, out = None, []
        for pct, chg, th in steps:
            notify, at = low_alert(pct, chg, th, at)
            out.append(notify)
        return out

    got = run([(21, False, 20), (20, False, 20), (21, False, 20), (20, False, 20), (30, False, 20), (20, False, 20)])
    assert got == [False, True, False, False, False, False], got
    assert run([(20, False, 20), (31, False, 20), (20, None, 20)]) == [True, False, True]
    assert run([(20, False, 20), (20, True, 20), (20, False, 20)]) == [True, False, True]
    assert run([(15, False, 20), (10, False, 10)]) == [True, True]   # ลดเกณฑ์แล้วต้องเตือนที่เกณฑ์ใหม่
    assert run([(5, False, 0)]) == [False]                          # ปิดแจ้งเตือน


def test_christmas_theme():
    """ธีมคริสต์มาส: สีครบเท่าธีมอื่น, ตัวหนังสืออ่านออกบนการ์ด (WCAG 4.5), ไฟประดับกะพริบสลับดวง"""
    from batterytray.settings_ui import THEMES
    assert "christmas" in THEMES, list(THEMES)
    C = THEMES["christmas"]["solid"]
    assert C.keys() == THEMES["classic"]["solid"].keys()

    def lum(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]

    def contrast(a, b):
        hi, lo = sorted((lum(a), lum(b)), reverse=True)
        return (hi + 0.05) / (lo + 0.05)

    for fg, bg in (("text", "card"), ("sub", "card"), ("sub", "bg"), ("charge", "card"), ("danger", "bg"),
                   ("text", "seg"), ("on_accent", "accent")):
        assert contrast(C[fg], C[bg]) >= 4.5, (fg, bg, contrast(C[fg], C[bg]))
    from batterytray.decor import light_string
    a, b = (light_string(300, 26, phase, C["bg"]) for phase in (0, 1))
    assert a.size == b.size == (300, 26) and a.tobytes() != b.tobytes()


def test_snow_falls():
    """หิมะ: ตกลงล่างเรื่อย ๆ, พ้นขอบล่างแล้ววนกลับขึ้นบน, ไม่หลุดออกด้านข้าง"""
    from batterytray.decor import make_snow, snow_at
    flakes = make_snow(300)
    assert len(flakes) >= 10 and len(make_snow(600)) > len(flakes)
    for f in flakes:
        path = [snow_at(f, i * 0.05, 300, 36) for i in range(1200)]  # 1 นาที
        assert all(0 <= x <= 300 and -4 <= y <= 40 for x, y in path)
        steps = [b[1] - a[1] for a, b in zip(path, path[1:])]
        assert any(s < 0 for s in steps) and all(s > 0 or s < -30 for s in steps)


def test_christmas_is_default():
    """ผู้ใช้ใหม่ได้ธีม Christmas, ผู้ใช้เดิมคงธีมที่บันทึกไว้, หิมะทั้งจอเฉพาะธีมนี้ช่วง ธ.ค.–ม.ค."""
    from batterytray.config import DEFAULTS
    from batterytray.settings_ui import THEMES, theme_of
    from batterytray.snow import snow_wanted
    assert DEFAULTS["theme"] == "christmas", DEFAULTS["theme"]
    assert theme_of({})[0] is THEMES["christmas"] and theme_of({"theme": "liquid"})[0] is THEMES["liquid"]
    assert [m for m in range(1, 13) if snow_wanted(DEFAULTS, m)] == [1, 12]
    assert not snow_wanted({**DEFAULTS, "snow": False}, 12) and not snow_wanted({**DEFAULTS, "theme": "vibrancy"}, 12)


def test_screen_snow_windows():
    """หิมะทั้งจอ: หน้าต่างหิมะต้องคลิกทะลุ ไม่แย่งโฟกัส ไม่ขึ้นใน Alt+Tab และหายหมดเมื่อปิด"""
    import ctypes
    import time
    from batterytray.snow import Snowfall
    u32 = ctypes.windll.user32
    snow = Snowfall()
    snow.set(True)
    try:
        end = time.time() + 5
        # รอจนทุกแผ่นถูกจัดวางและแสดง — ก่อนหน้านั้นทุกแผ่นอยู่ที่มุมจอ (0, 0)
        while not (snow.windows and all(u32.IsWindowVisible(ctypes.c_void_p(h)) for h in list(snow.windows))) and time.time() < end:
            time.sleep(0.05)
        wins = list(snow.windows)
        assert 8 <= len(wins) <= 32, len(wins)  # มากกว่านี้กิน CPU (120 หน้าต่าง = 40% ของหนึ่งคอร์)
        need = 0x80000 | 0x20 | 0x80 | 0x8 | 0x08000000  # LAYERED | TRANSPARENT | TOOLWINDOW | TOPMOST | NOACTIVATE
        assert all(u32.GetWindowLongW(ctypes.c_void_p(h), -20) & need == need for h in wins)

        def tops():
            r = (ctypes.c_long * 4)()
            return [u32.GetWindowRect(ctypes.c_void_p(h), r) and r[1] for h in wins]
        before = tops()
        time.sleep(0.5)
        moved = [b - a for a, b in zip(before, tops())]
        screen_h = u32.GetSystemMetrics(79)
        assert all(d > 0 or d < -screen_h / 2 for d in moved), moved  # ตกลงล่าง หรือสุดจอแล้ววนกลับขึ้นบน
    finally:
        snow.set(False)
    assert not any(u32.IsWindow(ctypes.c_void_p(h)) for h in wins) and not snow.windows


def test_snow_piles_up():
    """หิมะเกาะขอบการ์ด: เริ่มจากไม่มี แล้วพอกหนาขึ้นทั้งเหนือและใต้ขอบ โดยไม่ล้นปลายสองข้าง"""
    from batterytray.decor import CAP_H, CAP_UP, snow_cap
    bg, card, edge = "#0A1F18", "#113025", "#2E5D4A"

    def white(level):
        img = snow_cap(300, 1, level, bg, card, edge, seed=1)
        assert img.size == (300, CAP_H)
        px = img.load()
        return {(x, y) for x in range(300) for y in range(CAP_H) if min(px[x, y]) > 150}

    none, half, full = white(0), white(0.5), white(1)
    assert not none and 0 < len(half) < len(full), (len(none), len(half), len(full))
    assert any(y < CAP_UP - 1 for _, y in full) and any(y > CAP_UP + 1 for _, y in full)
    assert not any(x in (0, 299) for x, _ in full)


def test_manual_update_check_always_answers():
    """กดเช็คอัปเดตเองต้องได้คำตอบเสมอ: ล่าสุดแล้ว / มีใหม่ (ถามว่าจะอัปเดตไหม) / เช็คไม่ได้ (ถามว่าจะเปิดหน้าดาวน์โหลดไหม)"""
    from batterytray import i18n
    from batterytray.updater import manual_check_reply
    before = i18n.LANG
    try:
        for lang, latest, failed in (("th", "ใช้เวอร์ชันล่าสุดแล้ว", "เช็คอัปเดตไม่ได้"), ("en", "latest version", "Couldn't check")):
            i18n.LANG = lang  # เครื่อง build เป็น Windows ภาษาอังกฤษ
            text, yes = manual_check_reply({"tag": "v1.0.0"}, "1.0.0", "x")
            assert yes is None and latest in text and "v1.0.0" in text, text
            text, yes = manual_check_reply({"tag": "v1.1.0"}, "1.0.0", "ACTION")
            assert yes == "update" and "v1.1.0" in text and "ACTION" in text, text
            text, yes = manual_check_reply(None, "1.0.0", "x")
            assert yes == "page" and failed in text, text
    finally:
        i18n.LANG = before


def test_notify_uses_visible_icon():
    """ไอคอนที่ถูกซ่อนแจ้งเตือนไม่ขึ้น (Windows ทิ้งเงียบ ๆ) — ต้องแจ้งจากไอคอนที่มองเห็น"""
    from types import SimpleNamespace as NS
    from batterytray.alerts import visible_icon
    a, b = NS(visible=False), NS(visible=True)
    assert visible_icon([a, b]) is b and visible_icon([b, a]) is b and visible_icon([a]) is a


def test():
    test_manual_update_check_always_answers()
    test_notify_uses_visible_icon()
    test_christmas_theme()
    test_snow_piles_up()
    test_snow_falls()
    test_christmas_is_default()
    test_screen_snow_windows()
    test_razer_keyboard_tx()
    test_aula_charging()
    test_mouse_over_100()
    test_low_alert_once()
    i18n.LANG = "th"  # ค่าที่ตรวจด้านล่างเป็นภาษาไทย
    if not FROZEN:  # ทุกข้อความที่ครอบ t() ต้องมีคำแปล
        for f in Path(i18n.__file__).parent.rglob("*.py"):
            if f.name not in ("i18n.py", "selftest.py"):
                for key in re.findall(r'\bt\(\s*("(?:[^"\\]|\\.)*")', f.read_text(encoding="utf-8")):
                    assert ast.literal_eval(key) in i18n.EN, f"{f.name}: {key}"
    i18n.LANG = "en"
    assert i18n.t("{n} อุปกรณ์", n=2) == "2 devices" and i18n.t("ไม่มีคำแปล") == "ไม่มีคำแปล"
    i18n.set_language("th")
    assert i18n.t("{n} อุปกรณ์", n=2) == "2 อุปกรณ์"
    # Razer: เฟรมตาม openrazer, CRC = xor ไบต์ 2..87, คำตอบต้องตรงคำสั่งและสถานะสำเร็จ
    f = razer.frame(0x1F, razer.LEVEL)
    assert len(f) == 90 and (f[1], f[5], f[6], f[7], f[88]) == (0x1F, 2, 7, 0x80, 2 ^ 7 ^ 0x80)
    ok = bytearray(f)
    ok[0], ok[9] = razer.OK, 255
    assert razer.parse(bytes(ok), razer.LEVEL) == 255 and razer.parse(bytes(ok), razer.CHARGING) is None
    ok[0] = razer.ASLEEP
    assert razer.parse(bytes(ok), razer.LEVEL) is None
    # SteelSeries: Rival [%, ?, ชาร์จ] / Aerox (ค่า-1)×5 + บิตชาร์จ / ค่าเกินช่วง = เมาส์ปิด
    assert steelseries.parse(steelseries.RIVAL, bytes([64, 0, 1])) == (64, True)
    assert steelseries.parse(steelseries.AEROX_24G, bytes([0, 0x80 | 11])) == (50, True)
    assert steelseries.parse(steelseries.AEROX_24G, bytes([0, 21])) == (100, False)
    assert steelseries.parse(steelseries.AEROX_24G, bytes([0, 0])) is None
    assert steelseries.parse(steelseries.RIVAL, bytes([0, 0, 0])) is None
    assert is_newer("v1.2.0", "1.1.0") and is_newer("v1.10.0", "1.9.0")
    assert not is_newer("v1.1.0", "1.1.0") and not is_newer("v1.0.0", "1.1.0") and not is_newer("beta", "1.1.0")

    # ประมาณเวลาที่เหลือ: ข้อมูลน้อย/ช่วงชาร์จ → None
    H = 3600
    hist = []
    for i, p in enumerate([80, 78, 76, 74, 72, 70]):  # ลด 2% ทุก 24 นาที = 5%/ชม. รวม 2 ชม.
        record_history(hist, 1000 + i * 1440, p, False)
    assert round(estimate_remaining_h(hist, 1000 + 5 * 1440), 1) == 14.0  # 70% / 5%/ชม.
    assert round(estimate_remaining_h(hist, 1000 + 5 * 1440 + 4 * H), 1) == 10.0  # ผ่านไปอีก 4 ชม.
    assert estimate_remaining_h(hist[:3], 1000 + 2 * 1440) is None       # ยังไม่ถึง 2 ชม.
    hist2 = [[0, 90, False], [2 * H, 80, False], [3 * H, 60, True], [3 * H + 60, 85, False]]
    assert estimate_remaining_h(hist2, 3 * H + 60) is None               # เพิ่งชาร์จ เริ่มนับใหม่
    hist3 = [[0, 50, False], [H, 40, False], [2 * H, 70, False], [5 * H, 64, False]]
    assert round(estimate_remaining_h(hist3, 5 * H)) == 32               # ใช้เฉพาะช่วงหลังแบตเพิ่ม: 2%/ชม.
    pts, span = history_points([[-1, 80, False], [0, 100, False], [3.5 * 86400, 50, True], [7 * 86400, 0, False]],
                               7 * 86400, 108, 108)
    assert span == 7 * 86400 and pts == [(4, 4, False), (54, 54, True), (104, 104, False)]  # เก่ากว่า 7 วันถูกตัด
    pts, span = history_points([[10 * H, 80, False], [12 * H, 70, False]], 13 * H, 108, 108)
    assert span == 3 * H and pts[0][0] == 4 and fmt_span(span) == "3 ชม.ก่อน"  # แกนเริ่มที่จุดแรก
    assert history_points([], 0, 100, 100) == ([], 3600) and fmt_span(2 * 86400) == "2 วันก่อน"
    assert fmt_remaining(0.5) == "ไม่ถึง 1 ชม." and fmt_remaining(7.4) == "~7 ชม." and fmt_remaining(72) == "~3 วัน"
    old_hist = []
    record_history(old_hist, 0, 50, False)
    record_history(old_hist, 8 * 86400, 49, False)
    assert len(old_hist) == 1                                            # เก่ากว่า 7 วันถูกลบ
    rh = []
    record_history(rh, 0, 50, False)
    record_history(rh, 60, 50, False)
    assert len(rh) == 1                                                  # ค่าไม่เปลี่ยน ไม่เก็บซ้ำทุกนาที

    # ติดตั้งไว้ที่ถาวร: คัดลอกใหม่ / แทนตัวเดิม; ไม่ติดตั้งตอนรันจากซอร์ส
    import tempfile
    assert not needs_install()
    assert same_dir("C:\\Users\\X\\AppData\\Local\\BatteryTray", "c:\\users\\x\\appdata\\local\\batterytray\\")
    assert not same_dir("C:\\Users\\X\\Downloads", "C:\\Users\\X\\AppData\\Local\\BatteryTray")
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        src = d / "Downloads" / EXE_NAME
        src.parent.mkdir()
        src.write_bytes(b"MZ v2")
        dest = d / "Install" / EXE_NAME
        install_copy(src, dest)
        assert dest.read_bytes() == b"MZ v2"
        src.write_bytes(b"MZ v3")
        install_copy(src, dest)
        assert dest.read_bytes() == b"MZ v3"

    # กันเปิดซ้ำ: ตัวแรกได้ mutex, โปรเซสอื่นที่ขอชื่อเดียวกันต้องถูกปฏิเสธ
    name = f"Local\\BatteryTray.Test.{os.getpid()}"
    assert acquire_single_instance(0, name)
    probe = ("import sys; sys.path.insert(0, %r); from batterytray.system import acquire_single_instance; "
             "print(acquire_single_instance(0, %r))" % (str(APP_DIR), name))
    out = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, timeout=60).stdout.strip()
    assert out.endswith("False"), out

    # รายงานปัญหา: บรรทัดอุปกรณ์ + ลิงก์ issue form ที่กรอกค่าไว้
    from urllib.parse import parse_qs, urlparse
    devs = [{"key": "3554:f58e", "kind": "mouse", "name": "เมาส์"}, {"key": "usb:040b:0897", "kind": "headset",
            "name": "หูฟัง", "no_battery": True}, {"key": "logi:c547:1", "kind": None, "name": "Logi"}]
    lines = device_lines(devs, {"3554:f58e": [[65, True], "18/10 14:00"]}, lambda d: d["name"])
    assert lines == ["- เมาส์ `3554:f58e` mouse: 65% ชาร์จ (อ่านได้ล่าสุด 18/10 14:00)",
                     "- หูฟัง `usb:040b:0897` headset: ไม่ส่งค่าแบต", "- Logi `logi:c547:1` ?: ยังอ่านค่าไม่ได้"]
    assert device_lines([], {}, str) == ["- (ไม่พบอุปกรณ์ที่รองรับ)"]
    q = parse_qs(urlparse(issue_url("9.9.9", lines)).query)
    assert q["template"] == ["device-report.yml"] and q["version"][0].startswith("v9.9.9")
    assert q["devices"] == ["\n".join(lines)]

    # ดองเกิล Compx: รับทั้ง VID 3554 และ 373B, เลือกหน้า 0xFF02 ก่อน ไม่มีค่อยใช้หน้าผู้ผลิตที่ต่ำสุด
    hid_list = [
        {"vendor_id": 0x3554, "product_id": 0xF58E, "usage_page": 0xFF05, "usage": 0, "path": b"a5"},
        {"vendor_id": 0x3554, "product_id": 0xF58E, "usage_page": 0xFF02, "usage": 2, "path": b"a2"},
        {"vendor_id": 0x373B, "product_id": 0x1085, "usage_page": 0xFF04, "usage": 2, "path": b"b4"},
        {"vendor_id": 0x373B, "product_id": 0x1085, "usage_page": 0xFF03, "usage": 0, "path": b"b3"},
        {"vendor_id": 0x373B, "product_id": 0x1085, "usage_page": 0x0001, "usage": 2, "path": b"bm"},
        {"vendor_id": 0x046D, "product_id": 0xC547, "usage_page": 0xFF00, "usage": 2, "path": b"logi"},
    ]
    assert candidate_paths(hid_list) == {"3554:f58e": [(0xFF02, b"a2"), (0xFF05, b"a5")],
                                         "373b:1085": [(0xFF03, b"b3"), (0xFF04, b"b4")]}

    # รายงาน: VID:PID จาก key ของแต่ละแหล่ง
    assert [usb_key({"key": k}) for k in ("3554:f58e", "usb:040b:0897", "logi:c547:1", "hc:0x1038:0x12ad",
                                          "bt:WH-1000XM4", "none")] == ["3554:f58e", "040b:0897", "046d:c547",
                                                                        "1038:12ad", None, None]
    q = parse_qs(urlparse(issue_url("9.9.9", ["- x"], ["✅ a"])).query)
    assert q["hid"] == ["✅ a"] and "hid" not in parse_qs(urlparse(issue_url("9.9.9", ["- x"])).query)

    # สแกนอุปกรณ์: รวม collection ต่ออุปกรณ์, สถานะ ok/found/unsupported, ข้ามอุปกรณ์ HID มาตรฐาน
    scan_hid = [dict(d, product_string="VK 75 Wireless Receiver", manufacturer_string="") for d in hid_list[2:5]] + [
        {"vendor_id": 0x3554, "product_id": 0xF58E, "usage_page": 0xFF02, "usage": 2, "path": b"a2",
         "product_string": "2.4G Wireless Receiver", "manufacturer_string": "Compx"},
        {"vendor_id": 0x1234, "product_id": 0x0001, "usage_page": 0x0001, "usage": 6, "path": b"kbd",
         "product_string": "HID Keyboard", "manufacturer_string": ""},
        {"vendor_id": 0x25A7, "product_id": 0xFA70, "usage_page": 0xFF00, "usage": 1, "path": b"nk",
         "product_string": "NK mouse NANO dongle", "manufacturer_string": ""}]
    groups = group_hid(scan_hid)
    assert groups["373b:1085"]["pages"] == [(0xFF04, 2), (0xFF03, 0), (0x0001, 2)] and groups["373b:1085"]["paths"][0xFF03] == b"b3"
    devs = [{"key": "3554:f58e", "name": "เมาส์"}, {"key": "373b:1085", "name": "อุปกรณ์ 2.4G"},
            {"key": "usb:040b:0897", "name": "หูฟัง", "no_battery": True}, {"key": "bt:Buds", "name": "Buds"}]
    entries = build_entries(groups, devs, {"3554:f58e": (80, False), "bt:Buds": (55, True)},
                            {("373b:1085", 0xFF03): "0603ff" * 50, ("25a7:fa70", 0xFF00): "06"})
    got = [(e["key"], e["status"]) for e in entries]
    assert got == [("bt:Buds", "ok"), ("3554:f58e", "ok"), ("040b:0897", "info"), ("373b:1085", "found"),
                   ("25a7:fa70", "unsupported")], got
    lines = scan_lines(entries, max_desc=4)
    assert lines[0].startswith("✅ `bt:Buds`") and any("❔ `25a7:fa70` NK mouse NANO dongle" in x for x in lines)
    assert "    page 0xff03 usage 0x0000 desc 0603ff06…" in lines and "    page 0xff00 usage 0x0001 desc 06" in lines
    assert not any("1234:0001" in x for x in lines)                      # คีย์บอร์ด HID มาตรฐานไม่อยู่ในรายงาน
    assert scan_lines([]) == ["(ไม่พบอุปกรณ์)"]
    e2 = build_entries(groups, devs, {}, {}, {("25a7:fa70", 0xFF00): ["05" + "64" * 40, "0563"], ("x", 1): ["ff"]})
    nk = next(e for e in e2 if e["key"] == "25a7:fa70")
    assert nk["samples"] == {0xFF00: ["05" + "64" * 40, "0563"]}
    sl = scan_lines(e2, max_desc=0, max_samples=1, sample_bytes=4)
    assert "      ↳ ส่งออกมาเอง: 05646464…" in sl and not any("0563" in x for x in sl)   # จำกัดจำนวน/ความยาวได้

    # Valkyrie (ไดรเวอร์ทางการ VK75): เฟรม 0x20 0x01 + checksum, คำตอบ 20 01 00 %แบต
    assert battery_frame() == bytes([0x00, 0x20, 0x01]) + bytes(29) + bytes([0x21]) and len(battery_frame()) == 33
    assert parse_battery(bytes([0x20, 0x01, 0x00, 76]) + bytes(28)) == (76, None)
    assert parse_battery(bytes([0x20, 0x01, 0x00, 120])) == (100, None)          # ไดรเวอร์ปัดเกิน 100
    assert parse_battery(bytes([0x20, 0x01, 0x00, 0])) is None                   # 0 = ยังไม่รู้ค่า
    assert parse_battery(bytes([0x05, 0x77, 0x40])) is None                      # รายงานอื่นที่ไม่ใช่คำตอบ
    assert parse_battery(bytes([0x20, 0x02, 0x00, 50])) is None
    assert label("VK 75 Wireless Receiver") == "VK 75" and label("2.4G Dongle") == "คีย์บอร์ด Valkyrie"
    assert (0x05AC, 0x024F) in PRODUCTS

    class FakeVK:  # ดองเกิลจำลอง: ตอบรายงานอื่นก่อน แล้วค่อยตอบคำสั่งแบต — ตอบทางช่อง FakeVK.reply_on
        sent, devs, reply_on = [], {}, b"x"

        def __init__(self):
            self.queue, self.path = [bytes([0x07, 0x00])], None  # report ค้างจากก่อนส่งคำสั่ง ต้องถูกล้าง

        def open_path(self, p):
            self.path = p
            FakeVK.devs[p] = self

        def set_nonblocking(self, on): pass
        def close(self): pass

        def write(self, data):
            FakeVK.sent.append(bytes(data))
            assert not any(d.queue for d in FakeVK.devs.values()), "ต้องล้าง report ค้างก่อนเขียน"
            if FakeVK.reply_on:
                FakeVK.devs[FakeVK.reply_on].queue = [bytes([0x05, 0x77, 0x40]), bytes([0x20, 0x01, 0x00, 64]) + bytes(28)]
            return len(data)

        def read(self, n):
            return list(self.queue.pop(0)) if self.queue else []

    real_hid = valkyrie.hid
    try:
        valkyrie.hid = type("FakeHid", (), {"device": FakeVK})
        assert valkyrie.query(b"x") == (64, None) and FakeVK.sent == [battery_frame()]
        assert valkyrie.TRACE[b"x"] == ["write 33", "057740", "20010040" + "00" * 4]
        FakeVK.reply_on = b"y"  # ดองเกิลตอบทางอีกช่อง
        assert valkyrie.query(b"x", [b"x", b"y"]) == (64, None)
        assert valkyrie.TRACE[b"x"][1] == "(ช่อง 1) 057740"
        FakeVK.reply_on, FakeVK.sent = None, []  # ไม่ตอบเลย → ส่งซ้ำครบรอบแล้วบอก no reply
        assert valkyrie.query(b"x", wait=0.05) is None and len(FakeVK.sent) == 2
        assert valkyrie.TRACE[b"x"] == ["write 33", "write 33", "no reply"]
        assert parse_battery(bytes([0, 0x20, 0x01, 0, 55])) == (55, None)
        vkd = lambda path, page, iface, name="VK 75 Wireless Receiver": {
            "vendor_id": 0x05AC, "product_id": 0x024F, "usage_page": page, "usage": 0x61, "path": path,
            "interface_number": iface, "product_string": name}
        tried = []
        valkyrie.hid = type("FakeHid", (), {"enumerate": staticmethod(lambda: [
            vkd(b"kbd", 1, 0), vkd(b"ff60", 0xFF60, 2, ""), vkd(b"ff59", 0xFF59, 3, ""),  # ช่อง raw ไม่มีชื่อ
            {**vkd(b"other", 0xFF60, 3), "product_id": 0x0250}])})
        real_query = valkyrie.query
        valkyrie.query = lambda p, listen=(): tried.append(p) or ((70, None) if p == b"ff60" else None)
        try:
            [dev] = valkyrie.valkyrie_devices()
            assert dev["name"] == "VK 75"
            assert dev["read"]() == (70, None) and tried == [b"ff59", b"ff60"]  # MI_03 ก่อน แล้วจำช่องที่ตอบ
            tried.clear()
            assert dev["read"]() == (70, None) and tried == [b"ff60"]
            valkyrie.TRACE.update({b"ff59": ["write 33", "no reply"]})
            assert dev["debug"]() == ["mi3 0xff59: write 33 / no reply", "mi2 0xff60: (ยังไม่ได้ถาม)"]
            dbg = scan_lines(build_entries(group_hid([vkd(b"ff59", 0xFF59, 3)]), [dev], {}))
            assert "    ⇄ mi3 0xff59: write 33 / no reply" in dbg and any(" mi3" in x for x in dbg)
            valkyrie.hid.enumerate = staticmethod(lambda: [vkd(b"kbd", 1, 0, "Apple Keyboard"),
                                                           vkd(b"x", 0xFF00, 1, "Apple Keyboard")])
            assert valkyrie.valkyrie_devices() == []  # คีย์บอร์ด Apple ที่ใช้ VID:PID เดียวกันแต่ไม่มีช่อง FF60
        finally:
            valkyrie.query = real_query
    finally:
        valkyrie.hid = real_hid
    vk = group_hid([{"vendor_id": 0x05AC, "product_id": 0x024F, "usage_page": 1, "usage": 6, "path": b"kbd",
                     "product_string": "VK 75 Wireless Receiver", "manufacturer_string": ""},
                    {"vendor_id": 0x05AC, "product_id": 0x024F, "usage_page": 0xFFFF, "usage": 1, "path": b"ff"}])
    assert vk["05ac:024f"]["kbd_path"] == b"kbd"
    vk_lines = scan_lines(build_entries(vk, [], {}, {("05ac:024f", 1): "050109", ("05ac:024f", 0xFFFF): "06ffff"}))
    assert "    page 0x0001 usage 0x0006 desc 050109" in vk_lines and "    page 0xffff usage 0x0001 desc 06ffff" in vk_lines

    # อัปเดตตัวเอง: สลับไฟล์ได้, ถ้าวางไฟล์ใหม่ไม่ได้ต้องคืนตัวเดิม, ไฟล์โหลดไม่ครบต้องถูกปฏิเสธ
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        target, new = d / EXE_NAME, d / (EXE_NAME + ".new")
        target.write_bytes(b"MZ old")
        new.write_bytes(b"MZ new")
        swap_exe(target, new)
        assert target.read_bytes() == b"MZ new" and (d / (EXE_NAME + ".old")).read_bytes() == b"MZ old"
        target.write_bytes(b"MZ cur")
        try:
            swap_exe(target, d / "missing.exe")
        except OSError:
            pass
        assert target.read_bytes() == b"MZ cur"
        locked = d / (EXE_NAME + ".old")  # .old ลบไม่ได้ (จำลองด้วยโฟลเดอร์) → ต้องยังอัปเดตได้
        locked.unlink(missing_ok=True)
        locked.mkdir()
        new.write_bytes(b"MZ new2")
        swap_exe(target, new)
        assert target.read_bytes() == b"MZ new2" and len(list(d.glob(EXE_NAME + ".*.old"))) == 1
        locked.rmdir()
        src = d / "src.exe"
        src.write_bytes(b"MZ" + b"x" * 10)
        download_update(src.as_uri(), 12, d / "ok.exe")
        assert (d / "ok.exe").read_bytes()[:2] == b"MZ"
        for bad_size in (11, 13):
            try:
                download_update(src.as_uri(), bad_size, d / "bad.exe")
                raise AssertionError("ขนาดไม่ตรงต้องถูกปฏิเสธ")
            except ValueError:
                assert not (d / "bad.exe").exists() and not (d / "bad.exe.part").exists()

    # อุปกรณ์ไม่ส่งค่าแบต: ขึ้นเมื่อเคยเสียบ, บอกสถานะเสียบ/ถอดถูกต้อง
    real_present = nobattery.present_usb_keys
    try:
        nobattery.present_usb_keys = lambda: set()  # noqa: E731
        assert nobattery_devices({}) == []
        nobattery.present_usb_keys = lambda: {"040b:0897", "3554:f58e"}  # noqa: E731
        c = {}
        (hs,) = nobattery_devices(c)
        assert hs["kind"] == "headset" and hs["connected"]() and c["seen_nobat"] == ["040b:0897"]
        nobattery.present_usb_keys = lambda: set()  # noqa: E731
        (hs,) = nobattery_devices(c)
        assert not hs["connected"]()
    finally:
        nobattery.present_usb_keys = real_present

    # Compx: คำตอบจริงจาก capture / อุปกรณ์
    assert mouse_frame().hex() == "0804000000000000000000000000000049"
    assert mouse_parse(bytes.fromhex("0804000000026400104c00000000000087")) == (100, False)
    assert mouse_parse(bytes.fromhex("0804010000000000000000000000000048")) is None
    assert kb_frame().hex() == "134a01000000000000000000000000000000005e"
    assert kb_parse(bytes.fromhex("134a0100025201000000000000000000000000b3")) == (82, False)

    # Logitech: จำลองอุปกรณ์ HID++ ที่ index 1 มี 0x1004 อยู่ที่ feature index 0x08
    class FakeLogi:
        def __init__(self):
            self.out = []

        def write(self, p):
            idx, feat, fnsw = p[1], p[2], p[3]
            if idx != 1:
                self.out.append(bytes([0x10, idx, 0x8F, feat, fnsw, 0x09, 0]))
            elif feat == 0 and p[4:6] == b"\x10\x04":
                self.out.append(bytes([0x11, 1, 0, fnsw, 0x08]).ljust(20, b"\0"))
            elif feat == 0:
                self.out.append(bytes([0x11, 1, 0, fnsw, 0x00]).ljust(20, b"\0"))
            elif feat == 0x08:
                self.out.append(bytes([0x11, 1, 0x08, fnsw, 57, 0x04, 0x01]).ljust(20, b"\0"))
            return len(p)

        def read(self, n, t):
            return list(self.out.pop(0)) if self.out else []

    fake = FakeLogi()
    assert logi_battery(fake, 1) == (57, True)
    assert logi_battery(fake, 2) is None
    assert volt_to_pct(4200) == 100 and volt_to_pct(3800) == 50 and volt_to_pct(3300) == 0

    # HeadsetControl: รูปแบบ JSON ของ headsetcontrol -o json
    hc = headsetcontrol_parse(json.dumps({"devices": [
        {"device": "SteelSeries Arctis 7", "id_vendor": "0x1038", "id_product": "0x12ad",
         "battery": {"status": "BATTERY_CHARGING", "level": 64}},
        {"device": "HyperX Cloud", "id_vendor": "0x0951", "id_product": "0x16c4",
         "battery": {"status": "BATTERY_UNAVAILABLE", "level": -1}}]}))
    assert hc["hc:0x1038:0x12ad"] == ("SteelSeries Arctis 7", (64, True))
    assert hc["hc:0x0951:0x16c4"] == ("HyperX Cloud", None)
    assert headsetcontrol_parse("not json") == {}

    sys.stdout.reconfigure(encoding="utf-8")
    for dev in discover(load_cache()):
        if dev.get("no_battery"):
            print(f"{dev['name']}: " + ("เชื่อมต่ออยู่ (ไม่ส่งค่าแบต)" if dev["connected"]() else "ไม่ได้เสียบ"))
            continue
        print(tooltip(dev["name"], dev["read"]()))
