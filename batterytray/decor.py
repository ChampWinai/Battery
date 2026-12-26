"""ของตกแต่งหน้าต่างตามเทศกาล: สายไฟคริสต์มาส + หิมะตก"""
import math
import random
import time

from PIL import Image, ImageDraw, ImageFilter

BULBS = ("#FF4D4D", "#FFC93C", "#4ADE80", "#5BB8FF")
WIRE_H, HEIGHT = 26, 36  # สูงของสายไฟ / ทั้งแถบ (เผื่อที่ให้หิมะตกใต้ไฟ) — พิกเซลก่อนคูณสเกล DPI
BLINK_MS, SNOW_MS = 900, 50
SNOW = "#EAF4F0"


def light_string(w, h, phase, bg):
    """ภาพสายไฟกว้าง w สูง h — ดวงคู่/คี่สว่างสลับกันตาม phase (0/1); วาดใหญ่ 3 เท่าแล้วย่อให้ขอบเรียบ"""
    k = 3
    W, H = w * k, h * k
    img = Image.new("RGB", (W, H), bg)
    n = max(2, round(w / h / 1.2))  # จำนวนดวง
    step, r = W / n, H * 0.13

    def wire_y(x):  # สายหย่อนเป็นช่วง ช่วงละ 4 ดวง
        u = (x / (step * 4)) % 1
        return H * (0.12 + 0.28 * 4 * u * (1 - u))

    d = ImageDraw.Draw(img)
    d.line([(x, wire_y(x)) for x in range(0, W + k, k)], fill="#4B6B57", width=k + 1)
    bulbs = [((i + 0.5) * step, BULBS[i % len(BULBS)], i % 2 == phase) for i in range(n)]
    glow = Image.new("RGBA", (W, H), bg + "00")
    g = ImageDraw.Draw(glow)
    for x, color, lit in bulbs:
        if lit:
            y = wire_y(x) + r * 2
            g.ellipse((x - r * 2, y - r * 2, x + r * 2, y + r * 2), fill=color + "90")
    img.paste(glow.filter(ImageFilter.GaussianBlur(r * 0.8)), (0, 0), glow.filter(ImageFilter.GaussianBlur(r * 0.8)))
    for x, color, lit in bulbs:
        y = wire_y(x)
        d.rectangle((x - r * 0.5, y - k, x + r * 0.5, y + r * 0.8), fill="#2F4A3B")  # ขั้วหลอด
        fill = color if lit else Image.blend(Image.new("RGB", (1, 1), color), Image.new("RGB", (1, 1), bg), 0.55).getpixel((0, 0))
        d.ellipse((x - r, y + r * 0.6, x + r, y + r * 3.4), fill=fill)
    return img.resize((w, h), Image.LANCZOS)


def make_snow(w):
    """เกล็ดหิมะตามความกว้าง (ก่อนคูณสเกล): (x 0..1, จังหวะเริ่ม 0..1, รอบต่อวินาที, รัศมี, ระยะแกว่ง)"""
    rnd = random.Random(24)
    return [(rnd.random(), rnd.random(), rnd.uniform(0.16, 0.34), rnd.choice((0.8, 1.1, 1.5)), rnd.uniform(1, 4))
            for _ in range(max(10, round(w / 18)))]


def snow_at(flake, now, w, h):
    """ตำแหน่ง (x, y) ของเกล็ดหิมะ ณ วินาทีที่ now — ตกจากเหนือขอบบนถึงใต้ขอบล่างแล้ววนใหม่"""
    x, start, speed, _, sway = flake
    u = (start + now * speed) % 1
    return max(0, min(w, x * w + sway * math.sin(now * 1.5 + start * 6.28))), u * (h + 4) - 2


def animations_on():
    """False ถ้าผู้ใช้ปิดเอฟเฟกต์ภาพเคลื่อนไหวใน Windows (การช่วยการเข้าถึง)"""
    import ctypes
    on = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)  # SPI_GETCLIENTAREAANIMATION
    return bool(on.value)


def add_lights(parent, bg):
    """แถบสายไฟกะพริบ + หิมะตกด้านบนของ parent — หยุดและคืนภาพเองเมื่อหน้าต่างปิด"""
    import tkinter as tk

    import customtkinter as ctk
    from PIL import ImageTk
    scale = ctk.ScalingTracker.get_window_scaling(parent.winfo_toplevel())
    h, wire_h = round(HEIGHT * scale), round(WIRE_H * scale)
    strip = tk.Canvas(parent, height=h, width=1, bg=bg, highlightthickness=0, bd=0)
    strip.pack(fill="x")
    item = strip.create_image(0, 0, anchor="nw")
    state = {"frames": [], "phase": 0, "jobs": {}, "snow": []}
    born = time.monotonic()

    def resize(e):
        state["frames"] = [ImageTk.PhotoImage(light_string(e.width, wire_h, p, bg), master=strip) for p in (0, 1)]
        strip.itemconfigure(item, image=state["frames"][state["phase"]])
        strip.delete("snow")
        state["snow"] = [(f, strip.create_oval(0, 0, 0, 0, fill=SNOW, width=0, tags="snow"))
                         for f in make_snow(e.width / scale)]
        move_snow()

    def move_snow():
        now, w = time.monotonic() - born, strip.winfo_width()
        for f, oval in state["snow"]:
            (x, y), r = snow_at(f, now, w / scale, HEIGHT), f[3]
            strip.coords(oval, *(v * scale for v in (x - r, y - r, x + r, y + r)))

    def fall():
        move_snow()
        state["jobs"]["snow"] = strip.after(SNOW_MS, fall)

    def blink():
        state["phase"] ^= 1
        if state["frames"]:
            strip.itemconfigure(item, image=state["frames"][state["phase"]])
        state["jobs"]["blink"] = strip.after(BLINK_MS, blink)

    def stop(_):
        for job in state["jobs"].values():
            strip.after_cancel(job)
        state["frames"] = []  # ลบภาพบน UI thread ไม่ปล่อยให้ GC ของ thread อื่นลบ

    strip.bind("<Configure>", resize)
    strip.bind("<Destroy>", stop)
    if animations_on():
        state["jobs"] = {"blink": strip.after(BLINK_MS, blink), "snow": strip.after(SNOW_MS, fall)}
