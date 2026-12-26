"""ดองเกิล 2.4G Compx/ATK (VID 3554, 373B) — เมาส์ (ATK HUB) และคีย์บอร์ด (AULA)"""
from batterytray.i18n import t
import hid
import time


# ---------- 1. ดองเกิล Compx ----------

# 373B:1085 = ดองเกิล 1K ของ VXE R1 SE+ บางล็อต — โปรโตคอลเดียวกับ 3554 (HeyOkay/HaloBattery#36)
COMPX_VIDS = {0x3554, 0x373B}
VENDOR_PAGE = 0xFF02


def mouse_frame():
    f = [0x08, 0x04] + [0] * 15
    f[-1] = (0x55 - sum(f[:-1])) & 0xFF
    return bytes(f)


def mouse_parse(r):
    if len(r) < 10 or r[0] != 0x08 or r[1] != 0x04 or r[2] != 0 or r[6] > 100:
        return None
    return r[6], bool(r[7])


def kb_frame():
    f = bytearray(20)
    f[0], f[1], f[2] = 0x13, 0x4A, 1
    f[19] = sum(f[:19]) & 0xFF
    return bytes(f)


def kb_parse(r):
    if len(r) < 7 or r[0] != 0x13 or (r[1] & 0x7F) != 0x4A or not 0 < r[5] <= 100:
        return None
    return r[5], r[6] >> 4 == 1  # ไบต์ 6: 0x10 = เสียบสายชาร์จ, 0x01 = ใช้แบต


PROTOCOLS = {"mouse": (mouse_frame(), mouse_parse), "keyboard": (kb_frame(), kb_parse)}


def compx_query(path, kind, tries=8):
    """คืน (pct, charging) หรือ None ถ้าไม่ตอบ (หลับ/ไม่ใช่โปรโตคอลนี้)"""
    frame, parse = PROTOCOLS[kind]
    dev = hid.device()
    try:
        dev.open_path(path)
    except OSError:
        return None
    try:
        for _ in range(tries):
            if dev.write(frame) < 0:
                return None
            for _ in range(5):
                r = dev.read(64, 200)
                if not r:
                    break
                got = parse(r)
                if got:
                    return got
            time.sleep(0.2)
    except OSError:
        pass
    finally:
        dev.close()
    return None


def candidate_paths(infos):
    """{'vid:pid': [(page, path), ...]} ทุกช่องของผู้ผลิต (≥0xFF00) ต่อดองเกิล เรียงหน้า 0xFF02 ก่อน แล้วตามเลขหน้า"""
    out = {}
    for d in infos:
        if d["vendor_id"] not in COMPX_VIDS or d["usage_page"] < 0xFF00:
            continue
        out.setdefault(f"{d['vendor_id']:04x}:{d['product_id']:04x}", []).append((d["usage_page"], d["path"]))
    return {k: sorted(v, key=lambda pv: (pv[0] != VENDOR_PAGE, pv[0])) for k, v in out.items()}


def compx_devices(kinds, pages=None):
    """kinds/pages = cache ที่จำว่าดองเกิลไหนเป็นเมาส์/คีย์บอร์ด และตอบบนช่องหน้าไหน"""
    pages = {} if pages is None else pages
    labels = {"mouse": t("เมาส์"), "keyboard": t("คีย์บอร์ด"), None: t("อุปกรณ์")}
    devices = []
    for key, cands in candidate_paths(hid.enumerate()).items():
        dev = {"key": key, "kind": kinds.get(key), "name": f"{labels[kinds.get(key)]} 2.4G ({key})"}

        def read(cands=cands, key=key, dev=dev):
            kind, page = kinds.get(key), pages.get(key)
            if kind and page is not None:  # รู้แล้วว่าตอบช่องไหน — ลองตรงนั้นก่อน
                hit = [pv for pv in cands if pv[0] == page]
                res = hit and compx_query(hit[0][1], kind)
                if res:
                    return res
            for pg, path in cands:  # ยังไม่รู้ หรือที่เดิมไม่ตอบ — ลองทุกช่อง × ทุกแบบคำสั่ง
                for k in [kind] if kind else PROTOCOLS:
                    res = compx_query(path, k, tries=3)
                    if res:
                        kinds[key] = dev["kind"] = k
                        pages[key] = pg
                        dev["name"] = f"{labels[k]} 2.4G ({key})"
                        return res
            return None

        dev["read"] = read
        devices.append(dev)
    return devices
