"""เงื่อนไขแจ้งเตือนแบตต่ำ"""

REARM = 10  # แบตต้องสูงกว่าเกณฑ์เกินเท่านี้ก่อนถึงจะแจ้งใหม่ได้ (กันแจ้งซ้ำตอนค่าแกว่งรอบเกณฑ์)


def low_alert(pct, charging, threshold, alerted_at):
    """คืน (ควรแจ้งไหม, alerted_at ใหม่) — alerted_at = เกณฑ์ตอนที่แจ้งไปแล้ว หรือ None ถ้ายังไม่ได้แจ้ง"""
    if not threshold or charging or pct > threshold + REARM:
        return False, None
    if pct <= threshold and (alerted_at is None or threshold < alerted_at):
        return True, threshold
    return False, alerted_at
