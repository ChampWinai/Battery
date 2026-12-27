"""อัปเดตตัวเองจาก GitHub Releases"""
from pathlib import Path
import json
import os
import shutil
import sys
import time
from batterytray.config import EXE_NAME, FROZEN, RELEASES_API
from batterytray.i18n import t


def latest_release(api=RELEASES_API):
    """{tag, url, asset_url, asset_size} ของ Release ล่าสุด หรือ None ถ้าเช็คไม่ได้ (ออฟไลน์ ฯลฯ)"""
    import urllib.request
    try:
        req = urllib.request.Request(api, headers={"User-Agent": "BatteryTray"})
        with urllib.request.urlopen(req, timeout=10) as r:
            d = json.load(r)
        asset = next((a for a in d.get("assets", []) if a.get("name") == EXE_NAME), {})
        return {"tag": d["tag_name"], "url": d["html_url"],
                "asset_url": asset.get("browser_download_url"), "asset_size": asset.get("size")}
    except Exception:
        return None


def download_update(url, size, dest):
    """โหลด exe ใหม่ลง dest — ตรวจขนาดตรงกับ Release และเป็นไฟล์ exe (ขึ้นต้น MZ)"""
    import urllib.request
    part = dest.with_name(dest.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "BatteryTray"})
    with urllib.request.urlopen(req, timeout=60) as r, part.open("wb") as f:
        shutil.copyfileobj(r, f)
    data_ok = part.stat().st_size == size and part.read_bytes()[:2] == b"MZ"
    if not data_ok:
        part.unlink(missing_ok=True)
        raise ValueError(f"ไฟล์อัปเดตไม่สมบูรณ์ ({part.name})")
    os.replace(part, dest)


def swap_exe(target, new):
    """แทน target ด้วย new — exe ที่กำลังรันเปลี่ยนชื่อได้แต่เขียนทับไม่ได้ จึงย้ายตัวเดิมไปเป็น .old ก่อน"""
    old = target.with_name(target.name + ".old")
    try:
        old.unlink(missing_ok=True)
    except OSError:  # .old ยังถูกล็อก (ตัวเก่ายังไม่ปิด) — ใช้ชื่อใหม่ แล้วให้ cleanup_old_exe ลบทีหลัง
        old = target.with_name(f"{target.name}.{int(time.time())}.old")
    os.replace(target, old)
    try:
        os.replace(new, target)
    except OSError:
        os.replace(old, target)  # คืนตัวเดิม
        raise


def cleanup_old_exe():
    """ลบ BatteryTray.exe.old ที่เหลือจากการอัปเดต (ตัวเก่าอาจยังปิดไม่เสร็จ จึงลองซ้ำ)"""
    if not FROZEN:
        return
    exe = Path(sys.executable)
    for _ in range(30):
        left = []
        for old in exe.parent.glob(exe.name + "*.old"):
            try:
                old.unlink()
            except OSError:
                left.append(old)
        if not left:
            return
        time.sleep(1)


def manual_check_reply(rel, current, action):
    """(ข้อความ, สิ่งที่ทำถ้าตอบ "ใช่") เมื่อผู้ใช้กดเช็คเอง — "update" / "page" (เปิดหน้าดาวน์โหลด) / None = แค่บอก"""
    if not rel:
        return t("เช็คอัปเดตไม่ได้ — อาจไม่มีอินเทอร์เน็ต หรือ GitHub จำกัดจำนวนครั้งชั่วคราว\n\nเปิดหน้าดาวน์โหลดแทนไหม?"), "page"
    if not is_newer(rel["tag"], current):
        return t("ใช้เวอร์ชันล่าสุดแล้ว (v{version})", version=current), None
    return t("มีเวอร์ชันใหม่ {tag} (ตอนนี้ใช้ v{version})\n\n{action}?", tag=rel["tag"], version=current, action=action), "update"


def is_newer(tag, current):
    def parse(v):
        return tuple(int(x) for x in v.lstrip("vV").split(".") if x.isdigit())
    try:
        return parse(tag) > parse(current)
    except ValueError:
        return False
