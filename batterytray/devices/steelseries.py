"""เมาส์ไร้สาย SteelSeries (VID 1038) — คำสั่งตามตาราง battery_level ของ rivalcfg

  output report ID 0 ทาง interface ที่กำหนด แล้วอ่านคำตอบ:
  - Rival 3 Wireless / Rival 650: [0xAA, 0x01] → [%แบต, ?, ชาร์จ]
  - Aerox / Prime Wireless: [0x92] (สาย) หรือ [0xD2] (2.4G) → [?, ค่า] — บิตสูง = ชาร์จ, %แบต = (ค่า - 1) × 5
"""
import hid
import time

VID = 0x1038
RIVAL, AEROX_WIRED, AEROX_24G = [0xAA, 0x01], [0x92], [0xD2]
# PID → (ชื่อ, คำสั่ง, interface)
MODELS = {
    0x1830: ("Rival 3 Wireless", RIVAL, 3), 0x1872: ("Rival 3 Wireless Gen 2", RIVAL, 3),
    0x172B: ("Rival 650 Wireless", RIVAL, 0), 0x1726: ("Rival 650 Wireless", RIVAL, 0),
    **{p: ("Aerox 3 Wireless", AEROX_WIRED, 3) for p in (0x183A, 0x187A)},
    **{p: ("Aerox 3 Wireless", AEROX_24G, 3) for p in (0x1838, 0x1878)},
    **{p: ("Aerox 5 Wireless", AEROX_WIRED, 3) for p in (0x1854, 0x185E, 0x1862)},
    **{p: ("Aerox 5 Wireless", AEROX_24G, 3) for p in (0x1852, 0x185C, 0x1860)},
    **{p: ("Aerox 9 Wireless", AEROX_WIRED, 3) for p in (0x185A, 0x1876)},
    **{p: ("Aerox 9 Wireless", AEROX_24G, 3) for p in (0x1858, 0x1874)},
    **{p: ("Prime Wireless", AEROX_WIRED, 3) for p in (0x1842, 0x184A)},
    **{p: ("Prime Wireless", AEROX_24G, 3) for p in (0x1840, 0x1848)},
}


def parse(cmd, r):
    """(pct, charging) หรือ None ถ้าคำตอบไม่สมเหตุสมผล (เช่น เมาส์ปิดอยู่)"""
    if cmd == RIVAL:
        if len(r) < 3 or not 0 < r[0] <= 100:
            return None
        return r[0], bool(r[2])
    if len(r) < 2:
        return None
    pct = ((r[1] & 0x7F) - 1) * 5
    return (pct, bool(r[1] & 0x80)) if 0 <= pct <= 100 else None


def query(paths, cmd):
    for path in paths:
        dev = hid.device()
        try:
            dev.open_path(path)
            dev.set_nonblocking(True)
            while dev.read(64):  # ล้าง report ค้าง
                pass
            dev.set_nonblocking(False)
            if dev.write(bytes([0] + cmd)) < 0:
                continue
            got = parse(cmd, bytes(dev.read(64, 200)))
            if got:
                return got
        except OSError:
            pass
        finally:
            dev.close()
    return None


def steelseries_devices():
    groups = {}
    for d in hid.enumerate(VID):
        model = MODELS.get(d["product_id"])
        if model and d.get("interface_number") == model[2]:
            groups.setdefault(d["product_id"], []).append(d["path"])
    return [{"key": f"{VID:04x}:{pid:04x}", "kind": "mouse", "name": f"SteelSeries {MODELS[pid][0]}",
             "read": lambda paths=paths, cmd=MODELS[pid][1]: query(paths, cmd)} for pid, paths in groups.items()]
