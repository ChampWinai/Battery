"""เมาส์/คีย์บอร์ดไร้สาย Razer (VID 1532) — โปรโตคอลตามที่ openrazer ถอดไว้ (driver/razercommon, razerchromacommon)

  feature report 90 ไบต์: status, transaction id, 0 0, 0, ขนาดข้อมูล, class, id, args[80], crc (xor ไบต์ 2..87), 0
  คำสั่งอ่าน: แบต class 0x07 id 0x80, ชาร์จ class 0x07 id 0x84 — ค่าอยู่ที่ args[1] (แบต 0-255)
  transaction id ต่างกันตามรุ่น (0x1F / 0x3F / 0x9F / 0xFF) จึงลองทีละตัวแล้วจำไว้ — รุ่นไม่มีแบตตอบ "ไม่รองรับ" (ไม่ขึ้นไอคอน)
"""
import hid
import time

VID = 0x1532
TX_IDS = (0x1F, 0x3F, 0x9F, 0xFF)  # 0x9F = คีย์บอร์ดไร้สาย (BlackWidow V3 Pro/Mini, DeathStalker V2 Pro ฯลฯ)
OK, ASLEEP = 2, 4
LEVEL, CHARGING = 0x80, 0x84


def frame(tx, cmd):
    r = bytearray(90)
    r[1], r[5], r[6], r[7] = tx, 0x02, 0x07, cmd
    for b in r[2:88]:
        r[88] ^= b
    return bytes(r)


def parse(r, cmd):
    """ค่า args[1] หรือ None ถ้าไม่ใช่คำตอบของคำสั่งนี้ / อุปกรณ์หลับ"""
    if len(r) < 90 or r[0] != OK or r[6] != 0x07 or r[7] != cmd:
        return None
    return r[9]


def _ask(dev, tx, cmd, wait=0.06):
    dev.send_feature_report(b"\x00" + frame(tx, cmd))
    time.sleep(wait)  # ดองเกิลต้องส่งต่อไปถึงเมาส์ก่อน (openrazer รอ 31–60 ms)
    r = bytes(dev.get_feature_report(0, 91))
    return parse(r[1:], cmd)


def query(paths, known_tx=None):
    """(pct, charging, tx) หรือ None — ลองทุกช่องของอุปกรณ์ เพราะแต่ละรุ่นรับคำสั่งคนละช่อง"""
    for path in paths:
        dev = hid.device()
        try:
            dev.open_path(path)
            for tx in ([known_tx] if known_tx else TX_IDS):
                level = _ask(dev, tx, LEVEL)
                if level is not None:
                    chg = _ask(dev, tx, CHARGING)
                    return max(1, round(level * 100 / 255)), bool(chg), tx
        except (OSError, ValueError):
            pass
        finally:
            dev.close()
    return None


def razer_devices(known):
    """known = cache {vid:pid: {"tx", "kind", "name"}} — อุปกรณ์ที่เคยตอบค่าแบต (ตอนหลับตอบไม่ได้ แต่ยังควรมีไอคอน)"""
    groups = {}
    for d in hid.enumerate(VID):
        groups.setdefault(f"{d['vendor_id']:04x}:{d['product_id']:04x}", []).append(d)
    devices = []
    for key, ds in groups.items():
        paths = list(dict.fromkeys(d["path"] for d in ds))
        info = known.get(key)
        if not info:
            got = query(paths)
            if not got:
                continue  # รุ่นมีสาย / ไม่มีแบต
            pages = {(d["usage_page"], d["usage"]) for d in ds}
            info = known[key] = {"tx": got[2], "kind": "mouse" if (1, 2) in pages else "keyboard",
                                 "name": (ds[0].get("product_string") or "Razer").strip()}

        def read(paths=paths, info=info):
            got = query(paths, info["tx"])
            return got[:2] if got else None

        devices.append({"key": key, "kind": info["kind"], "name": info["name"], "read": read})
    return devices
