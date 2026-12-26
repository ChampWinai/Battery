"""หิมะตกทั้งจอของธีมคริสต์มาส — เฉพาะตอนหน้าตั้งค่าเปิดอยู่ ช่วงธันวาคม–มกราคม

  หิมะอยู่บนแผ่นโปร่งใสไม่กี่แผ่น (layered window แผ่นละ 16 เกล็ด) ที่วาดครั้งเดียวแล้วแค่เลื่อนตำแหน่งด้วยความเร็วต่างกัน
  — เบากว่าวาดภาพเต็มจอใหม่ทุกเฟรม หรือใช้หน้าต่างต่อเกล็ด
  ทุกแผ่นคลิกทะลุได้ ไม่แย่งโฟกัส และซ่อนเองเมื่อมีเกม / วิดีโอ / งานนำเสนอเต็มจอ
"""
import ctypes
import math
import random
import threading
import time
from ctypes import wintypes as w

from PIL import Image, ImageDraw

from batterytray.config import log_error
from batterytray.decor import SNOW, snow_at

FRAME_S = 1 / 25
MAX_TILES, TILE, GRID = 32, 480, 4  # จำนวนแผ่นสูงสุด, ด้านของแผ่น (ก่อนคูณสเกล), แผ่นละ 4×4 เกล็ด
# LAYERED | TRANSPARENT (คลิกทะลุ) | TOOLWINDOW (ไม่อยู่ใน Alt+Tab) | TOPMOST | NOACTIVATE
EX_STYLE = 0x80000 | 0x20 | 0x80 | 0x8 | 0x08000000
WS_POPUP = 0x80000000


def snow_season(month=None):
    """True ช่วงธันวาคม–มกราคม (month = None ใช้เดือนปัจจุบัน)"""
    return (month or time.localtime().tm_mon) in (12, 1)


def snow_wanted(settings, month=None):
    return settings.get("theme") == "christmas" and bool(settings.get("snow", True)) and snow_season(month)


def make_screen_snow(width):
    """แผ่นหิมะตามความกว้างจอ — รูปแบบเดียวกับ decor.make_snow (เม็ดใหญ่ตกเร็วกว่า ให้ดูมีระยะใกล้ไกล)
    แบ่งตำแหน่งเป็นช่องเท่า ๆ กันแล้วสุ่มในช่อง หิมะจึงกระจายทั่วจอ"""
    rnd = random.Random()
    n = max(8, min(MAX_TILES, width // 120))
    starts = rnd.sample(range(n), n)
    out = []
    for i in range(n):
        r = (2, 3, 2, 4)[i % 4]
        out.append(((i + rnd.random()) / n, (starts[i] + rnd.random()) / n, 0.026 + r * 0.008 + rnd.uniform(0, 0.012),
                    r, rnd.uniform(8, 30)))
    return out


def tile_pixels(r, scale):
    """(ขนาด, ไบต์ BGRA แบบ premultiplied) ของแผ่นโปร่งใสที่มีเกล็ดขอบนุ่มรัศมีราว r กระจายอยู่"""
    size, k, rnd = round(TILE * scale), 4, random.Random()
    alpha = Image.new("L", (size, size), 0)
    for i in range(GRID * GRID):  # หนึ่งเกล็ดต่อหนึ่งช่อง
        cell = size / GRID
        rad = max(1.0, (r + rnd.uniform(-0.5, 0.5)) * scale)
        box = math.ceil(rad) * 2 + 2
        dot = Image.new("L", (box * k, box * k), 0)
        c = box * k / 2
        ImageDraw.Draw(dot).ellipse((c - rad * k, c - rad * k, c + rad * k, c + rad * k), fill=215)
        alpha.paste(dot.resize((box, box), Image.LANCZOS), (int((i % GRID) * cell + rnd.random() * (cell - box)),
                                                           int((i // GRID) * cell + rnd.random() * (cell - box))))
    red, green, blue = (alpha.point([int(SNOW[i:i + 2], 16) * a // 255 for a in range(256)]) for i in (1, 3, 5))
    return size, Image.merge("RGBA", (blue, green, red, alpha)).tobytes()


class _Blend(ctypes.Structure):
    _fields_ = [("op", ctypes.c_ubyte), ("flags", ctypes.c_ubyte), ("alpha", ctypes.c_ubyte), ("fmt", ctypes.c_ubyte)]


def _api():
    """user32/gdi32 ชุดของโมดูลนี้ พร้อมชนิดพารามิเตอร์ (handle เป็น 64 บิต) — ไม่แก้ของกลางใน ctypes.windll"""
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    u.CreateWindowExW.restype = w.HWND
    u.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, *[ctypes.c_int] * 4,
                                  w.HWND, w.HMENU, w.HINSTANCE, w.LPVOID]
    u.UpdateLayeredWindow.argtypes = [w.HWND, w.HDC, ctypes.POINTER(w.POINT), ctypes.POINTER(w.SIZE), w.HDC, ctypes.POINTER(w.POINT),
                                      w.DWORD, ctypes.POINTER(_Blend), w.DWORD]
    u.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
    u.DestroyWindow.argtypes = [w.HWND]
    u.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    u.PeekMessageW.argtypes = [ctypes.POINTER(w.MSG), w.HWND, w.UINT, w.UINT, w.UINT]
    u.DispatchMessageW.argtypes = [ctypes.POINTER(w.MSG)]
    g.CreateCompatibleDC.restype, g.CreateCompatibleDC.argtypes = w.HDC, [w.HDC]
    g.CreateBitmap.restype = w.HBITMAP
    g.CreateBitmap.argtypes = [ctypes.c_int, ctypes.c_int, w.UINT, w.UINT, w.LPCVOID]
    g.SelectObject.restype, g.SelectObject.argtypes = w.HGDIOBJ, [w.HDC, w.HGDIOBJ]
    g.DeleteObject.argtypes, g.DeleteDC.argtypes = [w.HGDIOBJ], [w.HDC]
    return u, g


def _fullscreen_app():
    """True ถ้ามีเกม / วิดีโอ / งานนำเสนอเต็มจออยู่ (Windows เองก็งดแจ้งเตือนช่วงนี้)"""
    state = ctypes.c_int(0)
    ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state))
    return state.value in (2, 3, 4)  # BUSY, RUNNING_D3D_FULL_SCREEN, PRESENTATION_MODE


class Snowfall:
    """เปิด/ปิดหิมะทั้งจอ — ทุกแผ่นสร้าง ขยับ และลบบน thread เดียวกัน"""

    def __init__(self):
        self.windows = []
        self._stop, self._thread = None, None

    def set(self, on):
        if on == bool(self._thread and self._thread.is_alive()):
            return
        if on:
            self._stop = threading.Event()
            self._thread = threading.Thread(target=self._run, args=(self._stop,), daemon=True)
            self._thread.start()
        else:
            self._stop.set()
            self._thread.join(3)

    def _run(self, stop):
        u, g = _api()
        wins = []
        try:
            u.SetThreadDpiAwarenessContext(-4)  # พิกัดจริงของทุกจอ แม้สเกลต่างกัน
            scale = u.GetDpiForSystem() / 96
            screen = self._screen(u)
            flakes = make_screen_snow(round(screen[2] / scale))
            for f in flakes:
                wins.append(self._tile_window(u, g, *tile_pixels(f[3], scale)))
            self._loop(u, stop, flakes, wins, screen, scale)
        except Exception:
            log_error("snow")
        finally:
            self.windows = []
            for h in wins:
                u.DestroyWindow(h)

    @staticmethod
    def _screen(u):
        return tuple(u.GetSystemMetrics(i) for i in (76, 77, 78, 79))  # ทุกจอรวมกัน: x, y, กว้าง, สูง

    @staticmethod
    def _tile_window(u, g, size, pixels):
        h = u.CreateWindowExW(EX_STYLE, "Static", None, WS_POPUP, 0, 0, size, size, None, None, None, None)
        if not h:
            raise ctypes.WinError()
        dc = g.CreateCompatibleDC(None)
        bmp = g.CreateBitmap(size, size, 1, 32, pixels)
        old = g.SelectObject(dc, bmp)
        ok = u.UpdateLayeredWindow(h, None, None, ctypes.byref(w.SIZE(size, size)), dc, ctypes.byref(w.POINT(0, 0)), 0,
                                   ctypes.byref(_Blend(0, 0, 255, 1)), 2)  # AC_SRC_ALPHA, ULW_ALPHA
        g.SelectObject(dc, old)
        g.DeleteObject(bmp)
        g.DeleteDC(dc)
        if not ok:
            u.DestroyWindow(h)
            raise OSError("UpdateLayeredWindow")
        return h

    def _loop(self, u, stop, flakes, wins, screen, scale):
        msg, born, next_check, visible, changed = w.MSG(), time.monotonic(), 0, False, False
        self.windows = list(wins)
        while not stop.is_set():
            now = time.monotonic()
            while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                u.DispatchMessageW(ctypes.byref(msg))
            if now >= next_check:  # ทุกวินาที: เต็มจออยู่ไหม / จอเปลี่ยนขนาดไหม
                next_check, screen = now + 1, self._screen(u)
                show = not _fullscreen_app()
                changed, visible = show != visible, show
            if visible:
                x0, y0, sw, sh = screen
                for f, h in zip(flakes, wins):
                    x, y = snow_at(f, now - born, sw / scale + TILE, sh / scale, margin=TILE)
                    at = w.POINT(round(x0 + (x - TILE) * scale), round(y0 + y * scale))
                    u.UpdateLayeredWindow(h, None, ctypes.byref(at), None, None, None, 0, None, 0)  # เลื่อนอย่างเดียว — เบากว่า SetWindowPos ราวครึ่ง
            if changed:  # หลังวางตำแหน่งแล้ว ไม่ให้แผ่นโผล่ที่มุมจอก่อน
                changed = False
                for h in wins:
                    u.ShowWindow(h, 4 if visible else 0)  # SW_SHOWNOACTIVATE / SW_HIDE
            stop.wait(FRAME_S if visible else 1)
