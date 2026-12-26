"""หน้าต่างตั้งค่า + กราฟประวัติ (customtkinter)"""
from batterytray.i18n import set_language, t
import sys
import time
from batterytray.config import DEFAULTS, VERSION, log_error
from batterytray.decor import HEIGHT as LIGHTS_H, add_lights, add_snow_cap, animations_on
from batterytray.devices.headsetcontrol import HEADSETCONTROL_URL, headsetcontrol_exe
from batterytray.history import estimate_remaining_h, fmt_remaining, fmt_span, history_points
from batterytray.icons import level_color
from batterytray.snow import Snowfall, snow_season, snow_wanted
from batterytray.system import set_startup, startup_enabled


def work_area_height(root):
    """ความสูงจอที่ใช้ได้จริง (หัก taskbar) — fallback เป็นความสูงจอ"""
    try:
        import ctypes
        r = (ctypes.c_long * 4)()
        if ctypes.windll.user32.SystemParametersInfoW(0x30, 0, r, 0):  # SPI_GETWORKAREA
            return r[3] - r[1]
    except Exception:
        pass
    return root.winfo_screenheight()


GLASS = sys.getwindowsversion().build >= 22000  # Windows 11 — (Windows 10 กระจกเบลอทำให้ลากหน้าต่างกระตุก)

# ธีม (ui-ux-pro-max): "solid" = สีบนพื้นทึบ, "glass" = สีที่ใช้แทนเมื่อเป็นกระจก (สีจะถูกบวกกับพื้นเบลอ จึงต้องเข้มลง)
# tint = สีกระจก AABBGGRR (None = ไม่ใช้กระจก), R = มุมการ์ด, btn = มุมปุ่ม (None = แคปซูล), edge = ขอบการ์ด
_ZINC = {"bg": "#18181B", "card": "#27272A", "muted": "#2E2E33", "line": "#3F3F46", "border": "#52525B",
         "text": "#FAFAFA", "sub": "#A1A1AA", "danger": "#F87171", "charge": "#22C55E", "edge": "#3F3F46",
         "seg": "#52525B", "graph": "#E4E4E7"}
THEMES = {
    "vibrancy": {  # macOS Big Sur–Sequoia: กระจกฝ้า, มุมปานกลาง, น้ำเงินระบบ
        "label": "Vibrancy", "tint": 0xA82E2C2C, "R": 14, "btn": 8, "title": 22, "edge": True, "big_switch": True,
        "solid": {**_ZINC, "accent": "#0A84FF", "on_accent": "#FFFFFF", "accent_hover": "#0070E0", "on": "#0A84FF",
                  "knob": "#FFFFFF", "charge": "#30D158"},
        "glass": {"bg": "#000000", "card": "#141418", "muted": "#1C1C20", "line": "#2A2A2F", "border": "#3F3F46",
                  "seg": "#4A4A52", "edge": "#34343B", "accent": "#0050C8", "accent_hover": "#0044AA", "on": "#0050C8"}},
    "liquid": {  # Apple Liquid Glass: กระจกใส, การ์ดโค้งมาก + ขอบเรืองแสง, ปุ่มแคปซูล, สวิตช์เขียว iOS
        "label": "Liquid", "tint": 0x8C262628, "R": 22, "btn": None, "title": 26, "edge": True, "big_switch": True,
        "solid": {**_ZINC, "accent": "#FAFAFA", "on_accent": "#18181B", "accent_hover": "#D4D4D8", "on": "#30D158",
                  "knob": "#FFFFFF", "charge": "#30D158"},
        "glass": {"bg": "#000000", "card": "#141418", "muted": "#1C1C20", "line": "#2A2A2F", "border": "#3F3F46",
                  "seg": "#45454D", "edge": "#2C2C33"}},
    "minimal": {  # Minimal โทนเทา: ไม่มีขอบ, สีเฉพาะระดับแบต, ปุ่มหลักขาว
        "label": "Minimal", "tint": 0xB41C1C1C, "R": 14, "btn": 10, "title": 20, "edge": False, "big_switch": False,
        "solid": {**_ZINC, "accent": "#FAFAFA", "on_accent": "#18181B", "accent_hover": "#D4D4D8", "on": "#FAFAFA",
                  "knob": "#71717A"},
        "glass": {"bg": "#000000", "card": "#141416", "muted": "#1C1C1F", "line": "#2A2A2E", "border": "#3F3F46",
                  "knob": "#8A8A93", "seg": "#3F3F46"}},
    "classic": {  # ธีมเดิม v1.2–1.8: Dark slate + เขียว, พื้นทึบ
        "label": "Classic", "tint": None, "R": 16, "btn": 10, "title": 24, "edge": True, "big_switch": False,
        "solid": {"bg": "#0F172A", "card": "#1B2336", "muted": "#272F42", "line": "#2B3548", "border": "#475569",
                  "text": "#F8FAFC", "sub": "#94A3B8", "accent": "#22C55E", "on_accent": "#0F172A",
                  "accent_hover": "#16A34A", "on": "#22C55E", "knob": "#F8FAFC", "danger": "#EF4444",
                  "charge": "#22C55E", "edge": "#2B3548", "seg": "#22C55E", "graph": "#22C55E"},
        "glass": {}},
    "christmas": {  # คริสต์มาส: เขียวต้นสน + แดงซานต้า + ทอง, พื้นทึบ, มีสายไฟกะพริบด้านบน
        "label": "Christmas", "tint": None, "R": 16, "btn": None, "title": 24, "edge": True, "big_switch": True,
        "lights": True,
        "solid": {"bg": "#0A1F18", "card": "#113025", "muted": "#1A3F32", "line": "#24503F", "border": "#4F7F6B",
                  "text": "#FFF8E7", "sub": "#A9C7B8", "accent": "#C62828", "on_accent": "#FFFFFF",
                  "accent_hover": "#A81F1F", "on": "#D93636", "knob": "#FFF8E7", "danger": "#FF8A80",
                  "charge": "#FFD166", "edge": "#2E5D4A", "seg": "#B32424", "graph": "#FFD166"},
        "glass": {}},
}


def theme_of(settings):
    """(ธีม, สี, ใช้กระจกไหม) ตามที่ผู้ใช้เลือก — ธีมที่ไม่รู้จักใช้ค่าเริ่มต้น"""
    t = THEMES.get(settings.get("theme"), THEMES[DEFAULTS["theme"]])
    glass = GLASS and t["tint"] is not None
    return t, {**t["solid"], **(t["glass"] if glass else {})}, glass


def snow_on_card(card, T, C, seed):
    """หิมะเกาะขอบการ์ด (เฉพาะธีมคริสต์มาส)"""
    if T.get("lights"):
        add_snow_cap(card, T["R"], C["bg"], C["card"], C["edge"], seed)


def apply_glass(win, tint=None):
    """กระจกเทาเบลอ (Acrylic) + แถบชื่อธีมมืด — พื้นสีดำ (#000) ของหน้าต่างจะกลายเป็นกระจก
    และสีอื่นที่วาดจะถูกบวกเข้ากับกระจก (การ์ด #141416 จึงออกมาเป็นเทาอ่อนกว่าพื้นเล็กน้อย)"""
    try:
        import ctypes

        class Accent(ctypes.Structure):
            _fields_ = [("state", ctypes.c_int), ("flags", ctypes.c_int), ("color", ctypes.c_uint),
                        ("anim", ctypes.c_int)]

        class Data(ctypes.Structure):
            _fields_ = [("attr", ctypes.c_int), ("data", ctypes.c_void_p), ("size", ctypes.c_size_t)]

        hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(ctypes.c_int(1)), 4)  # แถบชื่อมืด
        if GLASS and tint is not None:
            accent = Accent(4, 2, tint, 0)  # ACCENT_ENABLE_ACRYLICBLURBEHIND
            ptr = ctypes.cast(ctypes.pointer(accent), ctypes.c_void_p)
            data = Data(19, ptr, ctypes.sizeof(accent))  # WCA_ACCENT_POLICY
            ctypes.windll.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(data))
    except Exception:
        pass


def brand_image(key):
    """โลโก้ยี่ห้อ (dashboard-icons) สำหรับการ์ด — None ถ้าไม่มีโลโก้ของยี่ห้อนั้น"""
    import base64
    import io

    import customtkinter as ctk
    from PIL import Image

    from batterytray.brand_logos import LOGOS
    brand = "logitech" if key.startswith("logi:") else "bluetooth" if key.startswith("bt:") else None
    if not brand:
        return None
    img = Image.open(io.BytesIO(base64.b64decode(LOGOS[brand])))
    return ctk.CTkImage(light_image=img, dark_image=img, size=(22, 22))


def start_ui_thread():
    """เริ่ม UI thread เดียวตลอดอายุแอป คืน queue รับงาน work(host) — ทุกหน้าต่างเป็น Toplevel ของ host
    ห้ามสร้าง CTk ใหม่ต่อหน้าต่าง: GC จาก thread อื่นจะลบ Tcl แล้วโปรแกรมตาย (Tcl_AsyncDelete)"""
    import queue
    import threading

    import customtkinter as ctk

    tasks = queue.Queue()

    def run():
        ctk.set_appearance_mode("dark")
        host = ctk.CTk()
        host.withdraw()

        def pump():
            try:
                work = tasks.get_nowait()
            except queue.Empty:
                pass
            else:
                try:
                    work(host)
                except Exception:
                    log_error("ui")
            host.after(50, pump)
        host.after(50, pump)
        host.mainloop()
    threading.Thread(target=run, daemon=True).start()
    return tasks


GLYPH = {"mouse": "\ue962", "keyboard": "\ue765", "headset": "\ue7f6", None: "\ue772"}  # Segoe MDL2 Assets


def hexc(rgb):
    return "#%02x%02x%02x" % rgb


def status_of(old, stale, C):
    """(ข้อความ, สี) — ข้อความกำกับเสมอ ไม่พึ่งสีอย่างเดียว"""
    if not old:
        return t("ยังไม่ทราบค่า"), C["sub"]
    pct, chg = old[0]
    if stale:
        return t("หลับอยู่ · ค่าล่าสุด {at}", at=old[1]), C["sub"]
    if chg:
        return t("⚡ กำลังชาร์จ"), C["charge"]
    if pct <= 20:
        return t("วิกฤต · ควรชาร์จ"), hexc(level_color(pct))
    if pct <= 40:
        return t("ต่ำ"), hexc(level_color(pct))
    return t("ปกติ"), hexc(level_color(pct))


def device_badge(parent, dev, color):
    """ไอคอนอุปกรณ์ไม่มีพื้นหลัง: โลโก้ยี่ห้อ (dashboard-icons) ถ้ามี ไม่งั้นใช้ glyph ตามชนิด"""
    import customtkinter as ctk
    badge = ctk.CTkFrame(parent, width=40, height=40, fg_color="transparent")
    badge.grid_propagate(False)
    img = brand_image(dev["key"])
    lbl = (ctk.CTkLabel(badge, text="", image=img) if img else
           ctk.CTkLabel(badge, text=GLYPH.get(dev.get("kind"), GLYPH[None]), font=("Segoe MDL2 Assets", 20),
                        text_color=color))
    lbl.place(relx=0.5, rely=0.5, anchor="center")
    return badge


def work_area():
    """(ซ้าย, บน, ขวา, ล่าง) ของจอหลัก หัก taskbar"""
    import ctypes
    r = (ctypes.c_long * 4)()
    ctypes.windll.user32.SystemParametersInfoW(0x30, 0, r, 0)  # SPI_GETWORKAREA
    return tuple(r)


def flyout_window(host, devices, settings, last, history=None, on_refresh=None):
    """แผงเล็กข้างนาฬิกาแบบ Windows 11: % ทุกอุปกรณ์ คลิกที่อื่นแล้วปิดเอง — คืน "settings" ถ้ากดปุ่มตั้งค่า"""
    import ctypes

    import customtkinter as ctk

    T, C, glass = theme_of(settings)
    TH, NUM = "Leelawadee UI", "Segoe UI Variable Display" if GLASS else "Segoe UI"
    result = {}
    root = ctk.CTkToplevel(host, fg_color=C["bg"])
    root.withdraw()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    body = ctk.CTkFrame(root, fg_color=C["bg"])
    body.pack(padx=12, pady=12, fill="both")
    ctk.CTkFrame(body, width=306, height=0, fg_color="transparent").pack()  # ความกว้างขั้นต่ำ
    if T.get("lights"):
        add_lights(body, C["bg"])
    ctk.CTkLabel(body, text=t("ทุกอุปกรณ์"), font=(TH, 13, "bold"), text_color=C["text"]).pack(anchor="w", padx=6, pady=(0, 6))
    shown = [d for d in devices if d["key"] != "none" and d["key"] not in settings["hidden"]]
    for dev in shown:
        card = ctk.CTkFrame(body, fg_color=C["card"], corner_radius=T["R"], border_width=1 if T["edge"] else 0,
                            border_color=C["edge"])
        card.pack(fill="x", pady=3)
        snow_on_card(card, T, C, dev["key"])
        card.grid_columnconfigure(1, weight=1)
        name = settings["names"].get(dev["key"], dev["name"])
        if dev.get("no_battery"):
            connected = dev["connected"]()
            text, scolor, color, pct = (t("● เชื่อมต่ออยู่ · รุ่นนี้ไม่ส่งค่าแบต") if connected else t("○ ไม่ได้เสียบดองเกิล"),
                                        C["sub"], C["sub"], None)
            value = "—"
        else:
            old, stale = last.get(dev["key"]), bool(dev.get("stale"))
            pct = old[0][0] if old else None
            text, scolor = status_of(old, stale, C)
            eta = fmt_remaining(estimate_remaining_h((history or {}).get(dev["key"], []), time.time()))
            if eta and old and not stale and not old[0][1]:
                text += t(" · เหลือ {eta}", eta=eta)
            color = hexc(level_color(pct)) if pct is not None and not stale else C["sub"]
            value = f"{pct}%" if pct is not None else "--"
        device_badge(card, dev, C["text"]).grid(row=0, column=0, rowspan=2, padx=(10, 6), pady=8)
        ctk.CTkLabel(card, text=name, font=(TH, 13, "bold"), text_color=C["text"], anchor="w").grid(
            row=0, column=1, sticky="ew", pady=(8, 0))
        ctk.CTkLabel(card, text=text, font=(TH, 11), text_color=scolor, anchor="w").grid(
            row=1, column=1, sticky="ew", pady=(0, 8))
        ctk.CTkLabel(card, text=value, font=(NUM, 20, "bold"), text_color=color, width=64, anchor="e").grid(
            row=0, column=2, rowspan=2, padx=(8, 14))
        if pct is not None:
            bar = ctk.CTkProgressBar(card, height=3, corner_radius=2, fg_color=C["line"], progress_color=color)
            bar.set(pct / 100)
            bar.grid(row=2, column=0, columnspan=3, sticky="ew", padx=12, pady=(0, 8))
    if not shown:
        ctk.CTkLabel(body, text=t("ยังไม่พบอุปกรณ์ที่รองรับ"), font=(TH, 12), text_color=C["sub"]).pack(pady=12)

    def close(action=None):
        result["action"] = action
        root.destroy()

    def btn(text, cmd):
        return ctk.CTkButton(foot, text=text, height=28, width=80, font=(TH, 12), fg_color="transparent",
                             hover_color=C["muted"], text_color=C["sub"], cursor="hand2",
                             corner_radius=14 if T["btn"] is None else T["btn"], command=cmd)

    foot = ctk.CTkFrame(body, fg_color="transparent")
    foot.pack(fill="x", pady=(6, 0))
    btn(t("ตั้งค่า"), lambda: close("settings")).pack(side="right")
    if on_refresh:
        btn(t("รีเฟรช"), lambda: (on_refresh(), close())).pack(side="right")

    root.update_idletasks()
    _, _, right, bottom = work_area()  # พิกัดจริงของจอ — ไม่ส่งขนาดให้ geometry เพราะ CTk จะคูณสเกล DPI ซ้ำ
    root.geometry(f"+{right - root.winfo_reqwidth() - 12}+{bottom - root.winfo_reqheight() - 12}")

    def style():
        apply_glass(root, T["tint"] if glass else None)
        try:  # มุมโค้งแบบแผงของ Windows 11
            hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
            ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(ctypes.c_int(2)), 4)
        except Exception:
            pass
        root.focus_force()

    def watch():
        """คลิกนอกแผง → ปิด: เช็คปุ่มเมาส์เอง เพราะ Windows อาจไม่ให้โฟกัสแผงที่เปิดจากไอคอน tray"""
        user32 = ctypes.windll.user32
        if user32.GetAsyncKeyState(0x01) & 0x8000 or user32.GetAsyncKeyState(0x02) & 0x8000:
            x, y = root.winfo_pointerxy()
            rx, ry = root.winfo_rootx(), root.winfo_rooty()
            if not (rx <= x < rx + root.winfo_width() and ry <= y < ry + root.winfo_height()):
                close()
                return
        root.after(60, watch)

    root.bind("<Escape>", lambda _: close())
    root.deiconify()
    root.after(0, style)
    root.after(200, watch)
    host.wait_window(root)
    return result.get("action")


def settings_window(host, devices, settings, last, on_save, history=None, on_scan=None, on_report=None, on_rescan=None,
                    open_scan=False):
    """หน้าต่างตั้งค่า (Toplevel ของ host บน UI thread)
    ดีไซน์: ui-ux-pro-max — Glassmorphism / Vibrancy (macOS Big Sur–Sequoia): กระจกฝ้าเบลอ, การ์ดโปร่งแสง
    ขอบขาวบาง, มุมโค้งปานกลาง, สีน้ำเงินระบบ (#0A84FF) สำหรับปุ่มหลัก/สวิตช์ — สถานะมีข้อความกำกับเสมอ"""
    import webbrowser

    import customtkinter as ctk

    T, C, glass = theme_of(settings)
    tint = T["tint"] if glass else None
    TH = "Leelawadee UI"
    NUM = "Segoe UI Variable Display" if GLASS else "Segoe UI"  # ตัวเลข/ละติน — ใกล้ SF Pro ของ Apple
    CARD = {"corner_radius": T["R"], "border_width": 1 if T["edge"] else 0, "border_color": C["edge"]}

    def rad(h):
        """มุมปุ่มตามธีม — None = แคปซูล"""
        return h // 2 if T["btn"] is None else min(T["btn"], h // 2)
    SWITCH = {"width": 40, "progress_color": C["on"], "button_color": C["knob"], "button_hover_color": C["border"],
              "fg_color": C["line"]}
    if T["big_switch"]:
        SWITCH.update(width=44, height=24, switch_width=44, switch_height=24)

    def focus_ring(entry):
        entry.bind("<FocusIn>", lambda _: entry.configure(border_color=C["border"]))
        entry.bind("<FocusOut>", lambda _: entry.configure(border_color=C["card"]))

    root = ctk.CTkToplevel(host, fg_color=C["bg"])
    root.title("Battery Tray")
    root.resizable(False, False)
    root.attributes("-topmost", True)
    root.after(0, lambda: apply_glass(root, tint))
    body = ctk.CTkFrame(root, fg_color=C["bg"])
    body.pack(padx=20, pady=16, fill="both")

    if T.get("lights"):
        add_lights(body, C["bg"])

    # ---- ส่วนหัว: ชื่อแอป + สรุปภาพรวม ----
    shown = [d for d in devices if d["key"] != "none"]
    known = [last[d["key"]][0][0] for d in shown if d["key"] in last]
    head = ctk.CTkFrame(body, fg_color="transparent")
    head.pack(fill="x")
    ctk.CTkLabel(head, text="Battery Tray", font=(NUM, T["title"], "bold"), text_color=C["text"]).pack(side="left")
    ctk.CTkLabel(head, text=f"v{VERSION}", font=(TH, 12), text_color=C["sub"]).pack(side="left", padx=8, pady=(8, 0))
    if on_scan:
        ctk.CTkButton(head, text=t("สแกนอุปกรณ์"), width=100, height=30, corner_radius=rad(30), font=(TH, 12),
                      fg_color=C["card"], hover_color=C["muted"], text_color=C["text"], cursor="hand2",
                      border_width=1, border_color=C["edge"],
                      command=lambda: show_scan()).pack(side="right")
    summary = t("{n} อุปกรณ์", n=len(shown)) + (t("  ·  ต่ำสุด {pct}%", pct=min(known)) if known else "")
    ctk.CTkLabel(body, text=summary, font=(TH, 13), text_color=C["sub"]).pack(anchor="w", pady=(0, 10))

    def draw_graph(parent, key):
        """กราฟ % ย้อนหลัง (สูงสุด 7 วัน) — เส้นเขียว, จุดเหลือง = ช่วงชาร์จ"""
        import tkinter as tk
        w, h, left, bottom = 460, 200, 34, 20
        cv = tk.Canvas(parent, width=w, height=h, bg=C["card"], highlightthickness=0)
        hist = list((history or {}).get(key, []))
        if hist:  # ค่าล่าสุดยังเป็นจริงจนถึงตอนนี้ — ลากเส้นต่อถึงขอบขวา
            hist.append([time.time(), hist[-1][1], hist[-1][2]])
        pts, span = history_points(hist, time.time(), w - left, h - bottom)
        for pct in (0, 25, 50, 75, 100):
            y = 4 + (100 - pct) / 100 * (h - bottom - 8)
            cv.create_line(left, y, w - 4, y, fill=C["line"])
            cv.create_text(left - 4, y, text=f"{pct}%", fill=C["sub"], font=(TH, 9), anchor="e")
        cv.create_text(left, h - 8, text=fmt_span(span), fill=C["sub"], font=(TH, 9), anchor="w")
        cv.create_text(w - 4, h - 8, text=t("ตอนนี้"), fill=C["sub"], font=(TH, 9), anchor="e")
        pts = [(x + left - 4, y, chg) for x, y, chg in pts]
        if len(pts) < 2:
            cv.create_text((w + left) / 2, (h - bottom) / 2, fill=C["sub"], font=(TH, 12),
                           text=t("ยังมีข้อมูลไม่พอ\nแอปจะเก็บค่าทุกครั้งที่ % เปลี่ยน"), justify="center")
        else:
            cv.create_line(*[c for x, y, _ in pts for c in (x, y)], fill=C["graph"], width=2)
            for x, y, chg in pts:
                if chg:
                    cv.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#EAB308", outline="")
        return cv

    graph_win = {}  # เปิดได้ทีละหน้าต่าง
    scan_win = {}

    def show_scan():
        """หน้าต่างสแกน: รันสแกนใน thread แยก แล้วแสดงสถานะทุกอุปกรณ์ + ปุ่มส่งผล"""
        import threading
        if scan_win.get("w") is not None and scan_win["w"].winfo_exists():
            scan_win["w"].focus_force()
            return
        top = ctk.CTkToplevel(root, fg_color=C["bg"])
        top.title(t("สแกนอุปกรณ์"))
        top.resizable(False, False)
        top.attributes("-topmost", True)
        top.after(0, lambda: apply_glass(top, tint))
        scan_win["w"] = top
        ctk.CTkLabel(top, text=t("สแกนอุปกรณ์"), font=(TH, 18, "bold"), text_color=C["text"]).pack(anchor="w", padx=18, pady=(14, 0))
        ctk.CTkLabel(top, text=t("อุปกรณ์ HID ทั้งหมดในเครื่อง · ส่งคำสั่งเฉพาะยี่ห้อที่รู้วิธีอ่านแบตแล้ว"),
                     font=(TH, 12), text_color=C["sub"]).pack(anchor="w", padx=18, pady=(0, 8))
        listbox = ctk.CTkScrollableFrame(top, width=460, height=300, fg_color=C["card"], **CARD)
        listbox.pack(padx=16, pady=(0, 8))
        status = ctk.CTkLabel(top, text=t("กำลังสแกน ~15 วินาที... ขยับเมาส์และกดปุ่มคีย์บอร์ดไว้ระหว่างนี้"),
                              font=(TH, 12), text_color=C["sub"])
        status.pack(anchor="w", padx=18)
        bar = ctk.CTkFrame(top, fg_color="transparent")
        bar.pack(fill="x", padx=16, pady=(8, 14))
        state = {}

        def btn(text, cmd, primary=False):
            return ctk.CTkButton(bar, text=text, height=36, corner_radius=rad(36), font=(TH, 13, "bold" if primary else "normal"),
                                 fg_color=C["accent"] if primary else "transparent", border_width=0 if primary else 1,
                                 border_color=C["border"], hover_color=C["accent_hover"] if primary else C["muted"],
                                 text_color=C["on_accent"] if primary else C["text"], cursor="hand2", command=cmd)

        send_btn = btn(t("ส่งผลสแกน"), lambda: on_report and threading.Thread(
            target=on_report, args=(state.get("entries"),), daemon=True).start(), primary=True)
        again_btn = btn(t("สแกนใหม่"), lambda: start())
        add_btn = btn(t("เพิ่มลงแถบงาน"), lambda: (top.destroy(), root.destroy(), on_rescan and on_rescan()))
        send_btn.pack(side="right")
        again_btn.pack(side="right", padx=(0, 8))

        def render(entries, new_found):
            for w in listbox.winfo_children():
                w.destroy()
            icon = {"ok": ("✓", C["charge"]), "info": ("ℹ", C["sub"]), "found": ("!", "#F59E0B"),
                    "unsupported": ("?", C["sub"])}
            for e in entries:
                row = ctk.CTkFrame(listbox, fg_color="transparent")
                row.pack(fill="x", pady=4, padx=4)
                mark, color = icon[e["status"]]
                ctk.CTkLabel(row, text=mark, font=(TH, 15), text_color=color, width=26).pack(side="left", anchor="n")
                col = ctk.CTkFrame(row, fg_color="transparent")
                col.pack(side="left", fill="x", expand=True)
                ctk.CTkLabel(col, text=f"{e['name']}  ·  {e['key']}", font=(TH, 13, "bold"), text_color=C["text"],
                             anchor="w", justify="left", wraplength=400).pack(anchor="w")
                ctk.CTkLabel(col, text=e["detail"], font=(TH, 12), text_color=C["sub"], anchor="w", justify="left",
                             wraplength=400).pack(anchor="w")
            if not entries:
                ctk.CTkLabel(listbox, text=t("ไม่พบอุปกรณ์"), font=(TH, 13), text_color=C["sub"]).pack(pady=20)
            counts = {k: sum(e["status"] == k for e in entries) for k in ("ok", "info", "found", "unsupported")}
            parts = [t("อ่านได้ {n}", n=counts["ok"])] + [f"{label} {counts[k]}" for k, label in
                                                (("found", t("อ่านไม่ได้")), ("unsupported", t("ยังไม่รองรับ")), ("info", t("ไม่ส่งค่าแบต")))
                                                if counts[k]]
            hint = t("  —  ส่งผลสแกนช่วยให้รองรับเพิ่มได้") if counts["found"] or counts["unsupported"] else ""
            status.configure(text=" · ".join(parts) + hint)
            if new_found and on_rescan:
                add_btn.pack(side="left")
            again_btn.configure(state="normal")
            send_btn.configure(state="normal")

        def start():
            again_btn.configure(state="disabled")
            send_btn.configure(state="disabled")
            add_btn.pack_forget()
            status.configure(text=t("กำลังสแกน ~15 วินาที... ขยับเมาส์และกดปุ่มคีย์บอร์ดไว้ระหว่างนี้"))
            box = {}

            def work():
                try:
                    box["r"] = on_scan()
                except Exception as exc:
                    box["err"] = exc

            def poll():
                if not top.winfo_exists():
                    return
                if "r" in box:
                    state["entries"] = box["r"][0]
                    render(*box["r"])
                elif "err" in box:
                    status.configure(text=t("สแกนไม่สำเร็จ: {err}", err=box["err"]))
                    again_btn.configure(state="normal")
                else:
                    top.after(200, poll)
            threading.Thread(target=work, daemon=True).start()
            top.after(200, poll)

        top.bind("<Escape>", lambda _: top.destroy())
        root.update_idletasks()
        top.geometry(f"+{root.winfo_rootx() + root.winfo_width() + 8}+{root.winfo_rooty()}")
        start()

    def show_graph(key, name):
        if graph_win.get("w") is not None and graph_win["w"].winfo_exists():
            graph_win["w"].destroy()
        top = ctk.CTkToplevel(root, fg_color=C["bg"])
        top.title(t("ประวัติแบต — {name}", name=name))
        top.resizable(False, False)
        top.attributes("-topmost", True)
        top.after(0, lambda: apply_glass(top, tint))
        ctk.CTkLabel(top, text=name, font=(TH, 16, "bold"), text_color=C["text"]).pack(anchor="w", padx=18, pady=(14, 0))
        ctk.CTkLabel(top, text=t("% แบตย้อนหลัง · จุดเหลือง = กำลังชาร์จ"), font=(TH, 12),
                     text_color=C["sub"]).pack(anchor="w", padx=18, pady=(0, 8))
        box = ctk.CTkFrame(top, fg_color=C["card"], **CARD)
        box.pack(padx=16, pady=(0, 16))
        draw_graph(box, key).pack(padx=12, pady=12)
        top.bind("<Escape>", lambda _: top.destroy())
        root.update_idletasks()
        top.geometry(f"+{root.winfo_rootx() + root.winfo_width() + 8}+{root.winfo_rooty()}")
        graph_win["w"] = top

    # ---- การ์ดอุปกรณ์ ----
    rows = []
    if not shown:
        empty = ctk.CTkFrame(body, fg_color=C["card"], **CARD)
        empty.pack(fill="x", pady=6)
        ctk.CTkLabel(empty, text=t("ยังไม่พบอุปกรณ์ที่รองรับ"), font=(TH, 15, "bold"),
                     text_color=C["text"]).pack(anchor="w", padx=18, pady=(16, 2))
        ctk.CTkLabel(empty, text=t("เสียบดองเกิล เปิดอุปกรณ์ แล้วคลิกขวาที่ไอคอน → ค้นหาอุปกรณ์ใหม่"),
                     font=(TH, 13), text_color=C["sub"]).pack(anchor="w", padx=18, pady=(0, 16))
    # ponytail: ประมาณจากความสูงจอ (ส่วนอื่นของหน้าต่าง ~700px, จอเตี้ยซ่อนคำอธิบายแถวเหลือ ~575px, การ์ด ~134px)
    screen_h = work_area_height(root) / ctk.ScalingTracker.get_window_scaling(root)
    if T.get("lights"):
        screen_h -= LIGHTS_H + 74 + 31  # แถบไฟ + แถวสวิตช์หิมะ + แถบชื่อหน้าต่าง
    compact = screen_h < 950
    CARD_H = 134
    MAX_CARDS = max(1, int(screen_h - (575 if compact else 700)) // CARD_H)
    devlist = (ctk.CTkScrollableFrame(body, height=MAX_CARDS * CARD_H, fg_color=C["bg"])
               if len(shown) > MAX_CARDS else ctk.CTkFrame(body, fg_color=C["bg"]))
    devlist.pack(fill="x")
    for dev in shown:
        if dev.get("no_battery"):
            connected = dev["connected"]()
            card = ctk.CTkFrame(devlist, fg_color=C["card"], **CARD)
            card.pack(fill="x", pady=4)
            snow_on_card(card, T, C, dev["key"])
            card.grid_columnconfigure(1, weight=1)
            device_badge(card, dev, C["text"] if connected else C["sub"]).grid(row=0, column=0, rowspan=2,
                                                                                 padx=(14, 8), pady=14)
            name = ctk.StringVar(value=settings["names"].get(dev["key"], dev["name"]))
            entry = ctk.CTkEntry(card, textvariable=name, font=(TH, 15, "bold"), text_color=C["text"],
                                 fg_color=C["card"], border_width=1, border_color=C["card"], corner_radius=8, height=32)
            entry.grid(row=0, column=1, sticky="ew", pady=(14, 0))
            focus_ring(entry)
            ctk.CTkLabel(card, text=t("● เชื่อมต่ออยู่ · รุ่นนี้ไม่ส่งค่าแบต") if connected else t("○ ไม่ได้เสียบดองเกิล"),
                         font=(TH, 12), text_color=C["charge"] if connected else C["sub"]).grid(
                row=1, column=1, sticky="w", padx=6, pady=(0, 14))
            ctk.CTkLabel(card, text="—", font=(NUM, 30, "bold"),
                         text_color=C["sub"]).grid(row=0, column=2, rowspan=2, padx=(8, 16))
            rows.append((dev, None, name))
            continue
        old = last.get(dev["key"])
        stale = bool(dev.get("stale"))
        pct = old[0][0] if old else None
        status, scolor = status_of(old, stale, C)
        eta = fmt_remaining(estimate_remaining_h((history or {}).get(dev["key"], []), time.time()))
        if eta and old and not stale and not old[0][1]:
            status += t(" · เหลือ {eta}", eta=eta)
        color = hexc(level_color(pct)) if pct is not None and not stale else C["sub"]

        card = ctk.CTkFrame(devlist, fg_color=C["card"], **CARD)
        card.pack(fill="x", pady=4)
        snow_on_card(card, T, C, dev["key"])
        card.grid_columnconfigure(1, weight=1)

        device_badge(card, dev, C["text"]).grid(row=0, column=0, rowspan=2, padx=(14, 8), pady=(14, 6))

        name = ctk.StringVar(value=settings["names"].get(dev["key"], dev["name"]))
        entry = ctk.CTkEntry(card, textvariable=name, font=(TH, 15, "bold"), text_color=C["text"],
                             fg_color=C["card"], border_width=1, border_color=C["card"], corner_radius=8, height=32)
        entry.grid(row=0, column=1, sticky="ew", pady=(14, 0))
        focus_ring(entry)
        status_row = ctk.CTkFrame(card, fg_color="transparent")
        status_row.grid(row=1, column=1, sticky="ew", padx=4, pady=(4, 0))
        ctk.CTkLabel(status_row, text=status, font=(TH, 12), text_color=scolor).pack(side="left", padx=2)
        hist_btn = ctk.CTkButton(status_row, text=t("ประวัติ ↗"), width=72, height=24, corner_radius=rad(24),
                                 font=(TH, 12), fg_color="transparent", hover_color=C["muted"],
                                 text_color=C["sub"], cursor="hand2")
        hist_btn.pack(side="right")
        hist_btn.configure(command=lambda k=dev["key"], n=name: show_graph(k, n.get().strip() or dev["name"]))

        ctk.CTkLabel(card, text=f"{pct}%" if pct is not None else "--", font=(NUM, 30, "bold"),
                     text_color=color).grid(row=0, column=2, rowspan=2, padx=(8, 16))

        bar = ctk.CTkProgressBar(card, height=6, corner_radius=3, fg_color=C["line"], progress_color=color)
        bar.set((pct or 0) / 100)
        bar.grid(row=2, column=0, columnspan=2, sticky="ew", padx=(16, 12), pady=(8, 14))

        show = ctk.BooleanVar(value=dev["key"] not in settings["hidden"])
        ctk.CTkSwitch(card, text=t("แสดงบนแถบงาน"), variable=show, font=(TH, 12), text_color=C["sub"],
                      **SWITCH).grid(row=2, column=2, sticky="e", padx=(0, 16), pady=(10, 14))
        rows.append((dev, show, name))

    # ---- ตั้งค่าทั่วไป ----
    ctk.CTkLabel(body, text=t("การตั้งค่า"), font=(TH, 12), text_color=C["sub"]).pack(anchor="w", padx=14, pady=(14, 4))
    gen = ctk.CTkFrame(body, fg_color=C["card"], **CARD)
    gen.pack(fill="x")
    snow_on_card(gen, T, C, "settings")
    gen.grid_columnconfigure(0, weight=1)

    def row_label(r, title, sub):
        f = ctk.CTkFrame(gen, fg_color="transparent")
        f.grid(row=r, column=0, sticky="w", padx=18, pady=8)
        ctk.CTkLabel(f, text=title, font=(TH, 14, "bold"), text_color=C["text"]).pack(anchor="w")
        if not compact:
            ctk.CTkLabel(f, text=sub, font=(TH, 12), text_color=C["sub"]).pack(anchor="w")

    def divider(r):
        ctk.CTkFrame(gen, height=1, fg_color=C["line"]).grid(row=r, column=0, columnspan=2, sticky="ew", padx=18)

    def segmented(r, options, current):
        var = ctk.StringVar(value=next((k for k, v in options.items() if v == current), next(iter(options))))
        ctk.CTkSegmentedButton(gen, values=list(options), variable=var, font=(TH, 12), height=30, corner_radius=rad(30),
                               selected_color=C["seg"], selected_hover_color=C["border"],
                               unselected_color=C["muted"], unselected_hover_color=C["line"],
                               fg_color=C["muted"], text_color=C["text"]).grid(row=r, column=1, padx=18, sticky="e")
        return var

    intervals = {t("30 วิ"): 30, t("1 นาที"): 60, t("5 นาที"): 300, t("15 นาที"): 900}
    alerts = {t("ปิด"): 0, "10%": 10, "20%": 20, "30%": 30}
    row_label(0, t("เปิดพร้อม Windows"), t("เริ่มทำงานเองทุกครั้งที่เปิดเครื่อง"))
    startup = ctk.BooleanVar(value=startup_enabled())
    ctk.CTkSwitch(gen, text="", variable=startup, **SWITCH).grid(row=0, column=1, padx=18, sticky="e")
    divider(1)
    row_label(2, t("อัปเดตค่าทุก"), t("ถี่ขึ้น = เห็นค่าใหม่เร็วขึ้น"))
    interval = segmented(2, intervals, settings["interval"])
    divider(3)
    row_label(4, t("แจ้งเตือนแบตต่ำ"), t("เด้งแจ้งเตือนครั้งเดียวเมื่อแบตต่ำกว่าค่านี้"))
    alert = segmented(4, alerts, settings["alert"])
    divider(5)
    row_label(6, t("แจ้งเตือนชาร์จเต็ม"), t("สำหรับอุปกรณ์ที่บอกสถานะการชาร์จ"))
    notify_full = ctk.BooleanVar(value=settings.get("notify_full", True))
    ctk.CTkSwitch(gen, text="", variable=notify_full, **SWITCH).grid(row=6, column=1, padx=18, sticky="e")
    divider(7)
    themes = {t["label"]: k for k, t in THEMES.items()}
    row_label(8, t("ธีม"), t("กดบันทึกแล้วหน้าต่างจะเปลี่ยนตามทันที"))
    theme = segmented(8, themes, settings.get("theme", DEFAULTS["theme"]))
    divider(9)
    languages = {t("อัตโนมัติ"): "auto", "ไทย": "th", "English": "en"}
    row_label(10, t("ภาษา"), t("มีผลเมื่อกดบันทึก"))
    language = segmented(10, languages, settings.get("language", "auto"))
    snow = ctk.BooleanVar(value=settings.get("snow", True))
    snowfall = Snowfall()

    def update_snow():
        snowfall.set(snow_wanted({**settings, "snow": snow.get()}) and animations_on())

    if T.get("lights") and snow_season():  # นอกเทศกาลไม่มีหิมะ จึงไม่แสดงสวิตช์
        divider(11)
        row_label(12, t("หิมะตกทั้งจอ"), t("เฉพาะตอนเปิดหน้านี้ · ธ.ค.–ม.ค."))
        ctk.CTkSwitch(gen, text="", variable=snow, command=update_snow, **SWITCH).grid(row=12, column=1, padx=18, sticky="e")

    if not headsetcontrol_exe():
        hint = ctk.CTkLabel(body, text=t("ใช้หูฟัง SteelSeries / Corsair / HyperX?  ดาวน์โหลด HeadsetControl ↗"),
                            font=(TH, 12), text_color=C["sub"], cursor="hand2")
        hint.pack(anchor="w", pady=(8, 0))
        hint.bind("<Button-1>", lambda _: webbrowser.open(HEADSETCONTROL_URL))

    msg = ctk.CTkLabel(body, text="", font=(TH, 12), text_color=C["danger"])  # pack เมื่อมี error เท่านั้น

    def save(*_):
        switches = [show for _, show, _ in rows if show is not None]
        if switches and not any(v.get() for v in switches):
            msg.configure(text=t("⚠ ต้องแสดงอย่างน้อย 1 อุปกรณ์ ไม่งั้นจะกลับมาเปิดหน้านี้ไม่ได้"))
            msg.pack(anchor="w", pady=(4, 0), before=bar)
            return
        settings["hidden"] = [d["key"] for d, show, _ in rows if show is not None and not show.get()]
        settings["names"] = {d["key"]: n.get().strip() for d, _, n in rows
                             if n.get().strip() and n.get().strip() != d["name"]}
        settings["interval"] = intervals[interval.get()]
        settings["alert"] = alerts[alert.get()]
        settings["notify_full"] = notify_full.get()
        settings["snow"] = snow.get()
        if startup.get() != startup_enabled():
            set_startup(startup.get())
        reopen = (themes[theme.get()] != settings.get("theme", DEFAULTS["theme"])
                  or languages[language.get()] != settings.get("language", "auto"))
        settings["theme"] = themes[theme.get()]
        settings["language"] = languages[language.get()]
        set_language(settings["language"])
        root.destroy()
        on_save()
        if reopen:  # เปิดหน้าตั้งค่าใหม่ด้วยธีมที่เลือก
            settings_window(host, devices, settings, last, on_save, history, on_scan, on_report, on_rescan)

    bar = ctk.CTkFrame(body, fg_color="transparent")
    bar.pack(fill="x", pady=(12, 0))
    ctk.CTkButton(bar, text=t("บันทึก"), font=(TH, 14, "bold"), height=36, width=110, corner_radius=rad(36),
                  fg_color=C["accent"], hover_color=C["accent_hover"], text_color=C["on_accent"],
                  cursor="hand2", command=save).pack(side="right")
    ctk.CTkButton(bar, text=t("ยกเลิก"), font=(TH, 14), height=36, width=96, corner_radius=rad(36), fg_color="transparent",
                  border_width=1, border_color=C["border"], hover_color=C["muted"], text_color=C["text"],
                  cursor="hand2", command=root.destroy).pack(side="right", padx=(0, 10))
    root.bind("<Return>", save)
    root.bind("<Escape>", lambda _: root.destroy())

    def center():
        root.update_idletasks()
        w, h = root.winfo_reqwidth(), root.winfo_reqheight()
        root.geometry(f"+{max(0, (root.winfo_screenwidth() - w) // 2)}+{max(0, (work_area_height(root) - h) // 2)}")
    root.after(10, center)
    if open_scan and on_scan:
        root.after(300, show_scan)
    # ผูกกับการปิดหน้าต่าง ไม่ใช่หลัง wait_window — ตอนบันทึกแล้วเปิดหน้าใหม่ wait_window ของหน้าเก่ายังไม่คืน
    root.bind("<Destroy>", lambda e: snowfall.set(False) if e.widget is root else None, add="+")
    update_snow()
    host.wait_window(root)
