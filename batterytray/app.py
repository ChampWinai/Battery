"""แอป tray: อ่านค่าเป็นรอบ, ไอคอน, แจ้งเตือน, เมนู"""
from batterytray.i18n import set_language, t
from pathlib import Path
import os
import pystray
import sys
import threading
import time
from batterytray.alerts import low_alert, visible_icon
from batterytray.config import (APP_DIR, DATA_DIR, DEFAULTS, ERROR_LOG, FROZEN, RELEASES_PAGE, UPDATE_EVERY_S, VERSION,
                                load_cache, log_error, save_cache)
from batterytray.devices import discover
from batterytray.history import estimate_remaining_h, fmt_remaining, record_history
from batterytray.report import device_lines, issue_url
from batterytray.scan import build_entries, group_hid, listen_reports, read_descriptors, scan_lines, OK
from batterytray.icons import make_icon, taskbar_is_light, tooltip
from batterytray.settings_ui import flyout_window, settings_window, start_ui_thread
from batterytray.system import INSTALL_DIR, WAIT_FLAG, acquire_single_instance, launch_cmd, message_box, needs_install, relaunch, self_install
from batterytray.updater import cleanup_old_exe, download_update, is_newer, latest_release, manual_check_reply, swap_exe


def app():
    if not acquire_single_instance(wait_s=20 if WAIT_FLAG in sys.argv else 0):
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, t("Battery Tray เปิดอยู่แล้ว — ดูที่ไอคอน % ข้างนาฬิกา\n(ถ้าไม่เห็น ให้กดลูกศร ^ บนแถบงาน)"), "Battery Tray", 0x40)
        return
    if needs_install():
        cleanup_old_exe()  # อัปเดตจาก v1.4.x ที่ Downloads ทิ้ง .old ไว้ — ลบก่อนย้ายไปที่ถาวร
        if self_install():
            return
    installed_from = sys.argv[sys.argv.index("--installed-from") + 1] if "--installed-from" in sys.argv else None
    threading.Thread(target=cleanup_old_exe, daemon=True).start()
    cache = load_cache()
    first_run = "settings" not in cache
    settings = {**DEFAULTS, **cache.get("settings", {})}
    cache["settings"] = settings
    set_language(settings.get("language", "auto"))
    last = cache.setdefault("last", {})
    all_devices = discover(cache)
    devices = [d for d in all_devices if not d.get("no_battery")] or [
        {"key": "none", "kind": None, "name": t("ไม่พบอุปกรณ์ที่รองรับ"), "read": lambda: None}]
    save_cache(cache)
    stop, wake, lock, settings_open = threading.Event(), threading.Event(), threading.Lock(), threading.Lock()
    alerted, full_notified = {}, set()
    history = cache.setdefault("history", {})
    icons = []

    def label(dev):
        return settings["names"].get(dev["key"], dev["name"])

    def refresh():
        with lock:
            light = taskbar_is_light()
            for dev, icon in zip(devices, icons):
                icon.visible = dev["key"] not in settings["hidden"]
                try:
                    res = dev["read"]()
                except Exception:
                    log_error(f"read {dev['key']}")
                    res = None
                name = label(dev)
                if res:
                    dev["stale"] = False
                    prev = last.get(dev["key"])
                    last[dev["key"]] = [list(res), time.strftime("%d/%m %H:%M")]
                    hist = history.setdefault(dev["key"], [])
                    record_history(hist, time.time(), res[0], res[1])
                    eta = None if res[1] else fmt_remaining(estimate_remaining_h(hist, time.time()))
                    icon.icon, icon.title = make_icon(res, light=light), tooltip(name, res, eta)
                    was_charging = bool(prev and prev[0][1])
                    full = res[0] >= 100 and (res[1] or was_charging)
                    if full and dev["key"] not in full_notified:
                        if settings.get("notify_full", True):
                            icon.notify(t("{name} ชาร์จเต็มแล้ว — ถอดสายได้เลย", name=name), t("ชาร์จเต็ม"))
                        full_notified.add(dev["key"])
                    elif not res[1] and res[0] < 100:
                        full_notified.discard(dev["key"])
                    warn, alerted[dev["key"]] = low_alert(res[0], res[1], settings["alert"], alerted.get(dev["key"]))
                    if warn:
                        icon.notify(t("{name} เหลือ {pct}% — ควรชาร์จ", name=name, pct=res[0]), t("แบตใกล้หมด"))
                elif dev["key"] in last:
                    dev["stale"] = True
                    old, at = last[dev["key"]]
                    icon.icon = make_icon(old, stale=True, light=light)
                    icon.title = t("{name}: {pct}% (ค่าล่าสุด {at}, ตอนนี้หลับอยู่)", name=name, pct=old[0], at=at)
                else:
                    icon.icon, icon.title = make_icon(None, light=light), tooltip(name, None)
            save_cache(cache)

    def run_scan():
        """สแกนทุกอุปกรณ์ HID (อ่านแบตเฉพาะแหล่งที่รองรับ) → (entries, มีอุปกรณ์อ่านได้ที่ยังไม่มีไอคอน)"""
        import hid
        with lock:  # ไม่ให้ชนกับรอบ refresh ที่คุยกับดองเกิลอยู่
            groups = group_hid(hid.enumerate())
            devs = discover(cache)
            results = {}
            for d in devs:
                if d.get("no_battery"):
                    continue
                try:
                    results[d["key"]] = d["read"]()
                except Exception:
                    log_error(f"scan read {d['key']}")
                    results[d["key"]] = None
            save_cache(cache)
        entries = build_entries(groups, devs, results)
        need = [e["key"] for e in entries if e["status"] != OK and not e["no_battery"]]
        # ฟังสิ่งที่อุปกรณ์ส่งออกมาเอง (อ่านอย่างเดียว) — บางดองเกิลส่งค่าแบตเป็นระยะ
        entries = build_entries(groups, devs, results, read_descriptors(groups, need), listen_reports(groups, need))
        tray_keys = {d["key"] for d in devices}
        new_found = any(results.get(d["key"]) and d["key"] not in tray_keys for d in devs)
        return entries, new_found

    def report_url(entries=None):
        if entries is None:
            entries, _ = run_scan()
        for max_desc, max_samples in ((96, 3), (24, 3), (0, 2), (0, 0)):  # GitHub รับ URL ได้ราว 8k ตัวอักษร
            url = issue_url(VERSION, device_lines(all_devices, last, label), scan_lines(entries, max_desc, max_samples))
            if len(url) < 7500:
                break
        return url

    def send_report(entries=None):
        """เปิดหน้า New Issue (เวอร์ชัน + อุปกรณ์ + ผลสแกน) และโฟลเดอร์ log ถ้ามี error.log ให้ลากแนบ"""
        import webbrowser
        try:
            webbrowser.open(report_url(entries))
        except Exception:
            log_error("report")
            webbrowser.open(issue_url(VERSION, device_lines(all_devices, last, label)))
        if ERROR_LOG.exists():
            os.startfile(DATA_DIR)

    def report_issue(*_):
        threading.Thread(target=send_report, daemon=True).start()

    def show_settings(host, scan=False):
        settings_window(host, all_devices, settings, last, on_save=wake.set, history=history,
                        on_scan=run_scan, on_report=send_report, on_rescan=rescan, open_scan=scan)

    ui_tasks = start_ui_thread()

    def open_ui(work):
        """เปิดหน้าต่างทีละอัน บน UI thread"""
        if not settings_open.acquire(blocking=False):
            return  # เปิดอยู่แล้ว

        def run(host):
            try:
                work(host)
            finally:
                settings_open.release()
        ui_tasks.put(run)

    def open_settings(*_, scan=False):
        open_ui(lambda host: show_settings(host, scan))

    flyout_closed = [0.0]

    def open_flyout(*_):
        if time.time() - flyout_closed[0] < 0.4:
            return  # คลิกไอคอนซ้ำตอนแผงเปิดอยู่ = ปิด ไม่ใช่เปิดใหม่

        def work(host):
            action = flyout_window(host, all_devices, settings, last, history=history, on_refresh=wake.set)
            flyout_closed[0] = time.time()
            if action == "settings":
                show_settings(host)
        open_ui(work)

    def quit_all(*_):
        stop.set()
        wake.set()
        for icon in icons:
            icon.stop()

    def rescan(*_):
        # ponytail: เริ่มโปรเซสใหม่แทนการเพิ่ม/ลบไอคอนสด ๆ
        cache.pop("kinds", None)
        cache.pop("compx_pages", None)
        cache.pop("logi", None)
        cache.pop("razer", None)
        save_cache(cache)
        relaunch(launch_cmd(), APP_DIR)
        quit_all()

    update = {}

    def notify(message, title):
        visible_icon(icons).notify(message, title)

    checking = threading.Lock()

    def manual_check(*_):
        """ผู้ใช้กดเช็คเอง → ตอบด้วยกล่องข้อความเสมอ เพราะการแจ้งเตือนของ Windows อาจถูกปิดอยู่"""
        if not checking.acquire(blocking=False):
            return  # กำลังเช็ค / กล่องคำตอบยังเปิดอยู่
        try:
            rel = check_update(manual=True)
            text, yes = manual_check_reply(rel, VERSION, update_label())
            if message_box(text, yes_no=bool(yes)):
                on_update() if yes == "update" else open_release_page()
        except Exception:
            log_error("manual update check")
        finally:
            checking.release()

    def check_update(manual=False, startup=False):
        """คืนข้อมูล Release ล่าสุด (None = เช็คไม่ได้ / ยังไม่ถึงเวลา)"""
        if not (manual or startup) and time.time() - cache.get("update_checked", 0) < UPDATE_EVERY_S:
            return None
        cache["update_checked"] = time.time()
        save_cache(cache)
        rel = latest_release()
        if not rel or not is_newer(rel["tag"], VERSION):
            return rel
        update.update(rel)
        for icon in icons:
            icon.update_menu()
        if not manual and cache.get("update_notified") != rel["tag"]:
            cache["update_notified"] = rel["tag"]
            save_cache(cache)
            notify(t("Battery Tray {tag} พร้อมแล้ว — คลิกขวาที่ไอคอน → {action}", tag=rel["tag"], action=update_label()), t("มีเวอร์ชันใหม่"))
        return rel

    def can_self_update():
        return FROZEN and bool(update.get("asset_url")) and isinstance(update.get("asset_size"), int)

    def update_label(*_):
        return t("อัปเดตเป็น {tag} ตอนนี้" if can_self_update() else t("ดาวน์โหลดเวอร์ชันใหม่ ({tag})"), tag=update.get("tag"))

    def open_release_page():
        import webbrowser
        webbrowser.open(update.get("url", RELEASES_PAGE))

    def run_update():
        target = Path(sys.executable)
        new = target.with_name(target.name + ".new")
        try:
            notify(t("กำลังดาวน์โหลด {tag}...", tag=update["tag"]), t("กำลังอัปเดต"))
            download_update(update["asset_url"], update["asset_size"], new)
            swap_exe(target, new)
        except Exception:
            log_error("self-update")
            new.unlink(missing_ok=True)
            notify(t("อัปเดตอัตโนมัติไม่สำเร็จ — เปิดหน้าดาวน์โหลดให้แล้ว"), t("อัปเดตไม่สำเร็จ"))
            open_release_page()
            return
        relaunch([str(target)], target.parent)
        quit_all()

    def on_update(*_):
        if can_self_update():
            threading.Thread(target=run_update, daemon=True).start()
        else:
            open_release_page()

    menu = pystray.Menu(pystray.MenuItem(update_label, on_update, visible=lambda _: bool(update)),
                        pystray.MenuItem(t("ดูแบตทั้งหมด"), open_flyout, default=True),
                        pystray.MenuItem(t("ตั้งค่า..."), open_settings),
                        pystray.MenuItem(t("รีเฟรช"), lambda *_: wake.set()),
                        pystray.MenuItem(t("สแกนอุปกรณ์..."), lambda *_: open_settings(scan=True)),
                        pystray.MenuItem(t("ค้นหาอุปกรณ์ใหม่"), rescan),
                        pystray.MenuItem(t("เช็คอัปเดต"),
                                         lambda *_: threading.Thread(target=manual_check, daemon=True).start()),
                        pystray.MenuItem(t("รายงานปัญหา / แจ้งอุปกรณ์"), report_issue),
                        pystray.Menu.SEPARATOR,
                        pystray.MenuItem(t("ออกจากโปรแกรม"), quit_all))
    for dev in devices:
        old = last.get(dev["key"])
        start = make_icon(old[0] if old else None, stale=bool(old), light=taskbar_is_light())
        icons.append(pystray.Icon("battery_" + dev["key"], start, label(dev), menu))
    for icon in icons[1:]:
        icon.run_detached()

    def loop():
        nonlocal installed_from
        show_first = first_run
        show_startup_check = True
        while not stop.is_set():
            refresh()
            check_update(startup=show_startup_check)
            show_startup_check = False
            if show_first:
                show_first = False
                open_settings()
            if installed_from:
                notify(t("ติดตั้งไว้ที่ {path} และตั้งให้เปิดพร้อม Windows แล้ว — ลบไฟล์เดิม ({file} ใน {folder}) ได้เลย",
                         path=INSTALL_DIR, file=Path(installed_from).name, folder=Path(installed_from).parent.name),
                       t("ติดตั้งเรียบร้อย"))
                installed_from = None
            wake.wait(settings["interval"])
            wake.clear()

    threading.Thread(target=loop, daemon=True).start()
    icons[0].run()
    os._exit(0)  # ไม่ให้ Python ลบ Tcl ของ UI thread ตอนปิดโปรแกรม (Tcl_AsyncDelete)
