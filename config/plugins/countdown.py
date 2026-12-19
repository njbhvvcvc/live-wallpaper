# -*- coding: utf-8 -*-
"""倒计时插件：距离目标日期还有多久（目标已过则显示「已过去」），20 种风格。

- 目标日期 / 时间在右侧「插件设置」里填：YYYY-MM-DD 与 HH:MM
- 默认按分钟刷新壁纸；打开「精确到秒」后按秒刷新
  （插件通过 tick_for() 声明刷新频率，主程序/编辑器据此定时重新合成）
"""

import datetime

from PIL import ImageDraw

import kawaii as K
from plugin_core import Plugin

DW, DH = 420, 170


def _s(name, card=None, layout="big", accent=None, glow=False, center=False, size=1.0,
       stroke=False, shadow=False, title=True):
    return {"name": name, "card": card, "layout": layout, "accent": accent, "glow": glow,
            "center": center, "size": size, "stroke": stroke, "shadow": shadow, "title": title}


SPECS = [
    _s("纯白描边", None, "big", stroke=True),                  # 0
    _s("玻璃卡片", "glass", "big"),                            # 1
    _s("深色玻璃", "dark", "big"),                             # 2
    _s("靛蓝实底", "primary", "big"),                          # 3
    _s("翻页钟", "dark", "flip"),                              # 4
    _s("胶囊单行", "pill", "inline"),                          # 5
    _s("描边框", "outline", "big", stroke=True),               # 6
    _s("左侧色条", "glass", "big", accent="left"),             # 7
    _s("顶部色条", "glass", "big", accent="top"),              # 8
    _s("四格方块", "glass", "boxes"),                          # 9
    _s("毛玻璃", "blur", "big"),                               # 10
    _s("极简单行", None, "inline", stroke=True),               # 11
    _s("大数字无底", None, "big", shadow=True, size=1.25, center=True, title=False),   # 12
    _s("渐变卡片", "gradient", "big"),                         # 13
    _s("信纸", "paper", "big"),                                # 14
    _s("霓虹", "dark", "big", glow=True),                      # 15
    _s("居中堆叠", "glass", "stack", center=True),             # 16
    _s("四格深色", "dark", "boxes"),                           # 17
    _s("四格靛蓝", "primary", "boxes"),                        # 18
    _s("迷你", None, "mini", stroke=True, size=0.8, title=False),   # 19
]
STYLES = [{"id": i, "name": s["name"]} for i, s in enumerate(SPECS)]


def _parse(config):
    """解析目标日期/时间；格式不对返回 None。"""
    ds = str(config.get("target_date") or "").strip().replace("/", "-").replace(".", "-")
    if not ds:
        return None
    try:
        d = datetime.datetime.strptime(ds, "%Y-%m-%d")
    except Exception:
        return None
    ts = str(config.get("target_time") or "00:00").strip() or "00:00"
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            t = datetime.datetime.strptime(ts, fmt)
            d = d.replace(hour=t.hour, minute=t.minute, second=t.second)
            break
        except Exception:
            continue
    return d


def _calc(config, now):
    target = _parse(config)
    if target is None:
        return None
    delta = target - now
    past = delta.total_seconds() < 0
    if past:
        delta = -delta
    days = delta.days
    h, rem = divmod(delta.seconds, 3600)
    m, s = divmod(rem, 60)
    title = str(config.get("title") or "").strip()
    if past:
        cap = (title + " 已过去") if title else "已过去"
    else:
        cap = ("距离 " + title) if title else "倒计时"
    return {"past": past, "days": days, "h": h, "m": m, "s": s, "target": target, "cap": cap}


class CountdownPlugin(Plugin):
    id = "countdown"
    name = "倒计时"
    group = "信息"
    version = "1.0"
    description = "距离目标日期还有多久（支持已过去）"
    icon = "timer"
    styles = STYLES
    default_size = (420, 170)
    resizable = True
    backdrop_styles = (10,)

    def default_config(self):
        # 默认目标：下一个元旦（一定是未来，不会一加进来就显示「已过去」）
        y = datetime.datetime.now().year + 1
        return {"title": "元旦", "target_date": "%d-01-01" % y, "target_time": "00:00", "seconds": False}

    def settings_schema(self):
        return [{"key": "title", "label": "标题（如 元旦 / 春节 / 生日）", "type": "text"},
                {"key": "target_date", "label": "目标日期（YYYY-MM-DD）", "type": "text"},
                {"key": "target_time", "label": "目标时间（HH:MM）", "type": "text"},
                {"key": "seconds", "label": "精确到秒（每秒刷新）", "type": "bool"}]

    def tick_for(self, config, layer=None):
        return "second" if config.get("seconds") else "minute"

    # ---------- 渲染 ----------
    def render(self, layer, size, config):
        w, h = size
        spec = SPECS[min(max(int(layer.style or 0), 0), len(SPECS) - 1)]
        info = _calc(config, datetime.datetime.now())
        if info is None:
            return K.placeholder(w, h, "倒计时", "在右侧「插件设置」填目标日期 YYYY-MM-DD", "timer").convert("RGBA")
        k = K.scale_k(w, h, DW, DH)
        card, fg, fg2, stroke, s = K.widget_card(w, h, spec["card"], spec["accent"], spec["glow"],
                                                 getattr(layer, "_backdrop", None))
        d = ImageDraw.Draw(card)
        on_photo = spec["card"] in (None, "outline")
        sw = max(1, int(round(2.4 * k))) if (stroke or (on_photo and spec["stroke"])) else 0
        sf = (0, 0, 0, 165) if sw else None
        main = (255, 255, 255, 246) if on_photo else fg
        sub = (232, 238, 255, 226) if on_photo else fg2
        shadow = spec["shadow"] and on_photo

        def T(xy, t, f, fill, anchor="la"):
            K.draw_text(d, xy, t, f, fill, anchor, sw, sf, shadow=shadow)

        pad = (16 if on_photo else 12) * k
        x0, y0, x1, y1 = pad + s, pad + s, w - pad - s, h - pad - s
        show_sec = bool(config.get("seconds"))
        sub_s = ("%02d:%02d:%02d" % (info["h"], info["m"], info["s"]) if show_sec
                 else "%02d:%02d" % (info["h"], info["m"]))
        lay = spec["layout"]
        if lay == "big":
            self._big(d, (x0, y0, x1, y1), k, info, spec, main, sub, sub_s, T)
        elif lay == "inline":
            self._inline(d, (x0, y0, x1, y1), k, info, spec, main, T, show_sec)
        elif lay in ("boxes", "flip"):
            self._boxes(d, (x0, y0, x1, y1), k, info, spec, main, sub, show_sec, T, flip=(lay == "flip"))
        elif lay == "stack":
            self._stack(d, (x0, y0, x1, y1), k, info, spec, main, sub, sub_s, T)
        else:
            self._mini(d, (x0, y0, x1, y1), k, info, spec, main, sub_s, T)
        return card

    def _big(self, d, box, k, info, spec, main, sub, sub_s, T):
        x0, y0, x1, y1 = box
        ww, hh = x1 - x0, y1 - y0
        center = spec["center"]
        size = spec["size"]
        days_s = str(info["days"])
        f_cap = K.fit_font(d, info["cap"], "ui", 14 * k, ww * 0.55)
        f_big = K.fit_font(d, days_s, "num", 60 * k * size, ww * (0.62 if not center else 0.72))
        f_unit = K.font("bold", 22 * k * size)
        f_sub = K.font("num", 21 * k * size)
        tw_num = K.text_w(d, days_s, f_big)
        tw_unit = K.text_w(d, "天", f_unit)
        total = tw_num + 6 * k + tw_unit
        top_h = 20 * k if spec["title"] else 0
        if spec["title"]:
            if center:
                T(((x0 + x1) / 2, y0), info["cap"], f_cap, sub, "ma")
            else:
                T((x0, y0), info["cap"], f_cap, sub, "la")
                T((x1, y0 + 2 * k), info["target"].strftime("%Y-%m-%d %H:%M"), K.font("ui", 11 * k), sub, "ra")
        cy = y0 + top_h + (hh - top_h) * 0.50
        bx = ((x0 + x1) / 2 - total / 2) if center else x0
        T((bx, cy - 4 * k), days_s, f_big, main, "lm")
        T((bx + tw_num + 6 * k, cy + 14 * k * size), "天", f_unit, main, "lm")
        if center:
            T(((x0 + x1) / 2, y1), sub_s, f_sub, main, "md")
        else:
            T((x1, y1), sub_s, f_sub, main, "rd")

    def _inline(self, d, box, k, info, spec, main, T, show_sec):
        x0, y0, x1, y1 = box
        ww = x1 - x0
        t = "%s %d 天 %s" % (info["cap"], info["days"],
                             "%02d:%02d:%02d" % (info["h"], info["m"], info["s"])
                             if show_sec else "%02d:%02d" % (info["h"], info["m"]))
        f = K.fit_font(d, t, "bold", 22 * k * spec["size"], ww)
        T(((x0 + x1) / 2, (y0 + y1) / 2), t, f, main, "mm")

    def _boxes(self, d, box, k, info, spec, main, sub, show_sec, T, flip=False):
        x0, y0, x1, y1 = box
        ww, hh = x1 - x0, y1 - y0
        units = [("天", info["days"]), ("时", info["h"]), ("分", info["m"])]
        if show_sec:
            units.append(("秒", info["s"]))
        n = len(units)
        gap = 8 * k
        bw = (ww - gap * (n - 1)) / n
        kind = spec["card"]
        if flip:
            tile, t_fg, lab_fg = (26, 30, 46), (255, 255, 255), sub
        elif kind == "primary":
            tile, t_fg, lab_fg = (255, 255, 255), K.PRIMARY_DEEP, (226, 232, 255)
        elif kind == "dark":
            tile, t_fg, lab_fg = (38, 46, 72), (255, 255, 255), (200, 210, 240)
        elif kind in (None, "outline"):
            tile, t_fg, lab_fg = None, main, sub
        else:
            tile, t_fg, lab_fg = K.PRIMARY, (255, 255, 255), (255, 255, 255)
        f_lab = K.font("ui", 12 * k)
        top = y0 + (20 * k if spec["title"] else 0)
        if spec["title"]:
            f_cap = K.fit_font(d, info["cap"], "ui", 14 * k, ww * 0.55)
            if flip:
                T(((x0 + x1) / 2, y0), info["cap"], f_cap, lab_fg, "ma")
            else:
                T((x0, y0), info["cap"], f_cap, lab_fg, "la")
                T((x1, y0 + 2 * k), info["target"].strftime("%Y-%m-%d %H:%M"), K.font("ui", 11 * k), lab_fg, "ra")
        th = (y1 - top) * (0.76 if not flip else 0.72)
        ty1 = top + th
        r = 10 * k
        for i, (lab, val) in enumerate(units):
            bx = x0 + i * (bw + gap)
            cx = bx + bw / 2
            val_s = str(val)
            if flip:
                d.rounded_rectangle((bx, top, bx + bw, ty1), radius=r, fill=tile)
                mid = (top + ty1) / 2
                d.line((bx + 2 * k, mid, bx + bw - 2 * k, mid), fill=(12, 15, 24), width=max(1, int(round(1.5 * k))))
                f_val = K.fit_font(d, val_s, "num", 38 * k, bw - 12 * k)
                T((cx, mid), val_s, f_val, t_fg, "mm")
                T((cx, y1), lab, f_lab, lab_fg, "md")
            else:
                if tile is not None:
                    d.rounded_rectangle((bx, top, bx + bw, ty1), radius=r, fill=tile)
                else:
                    d.rounded_rectangle((bx, top, bx + bw, ty1), radius=r, outline=(255, 255, 255),
                                        width=max(1, int(round(1.5 * k))))
                f_val = K.fit_font(d, val_s, "num", 34 * k, bw - 14 * k)
                T((cx, top + th * 0.42), val_s, f_val, t_fg, "mm")
                T((cx, ty1 - 6 * k), lab, f_lab, t_fg if tile is not None else lab_fg, "md")

    def _stack(self, d, box, k, info, spec, main, sub, sub_s, T):
        x0, y0, x1, y1 = box
        ww, hh = x1 - x0, y1 - y0
        cx = (x0 + x1) / 2
        if spec["title"]:
            T((cx, y0), info["cap"], K.fit_font(d, info["cap"], "ui", 14 * k, ww * 0.7), sub, "ma")
        days_s = str(info["days"])
        f_big = K.fit_font(d, days_s, "num", 52 * k * spec["size"], ww * 0.8)
        cy = y0 + hh * 0.44
        T((cx, cy), days_s, f_big, main, "mm")
        T((cx, cy + 34 * k), "天 · " + sub_s, K.font("bold", 16 * k), main, "ma")
        T((cx, y1), info["target"].strftime("%Y-%m-%d %H:%M"), K.font("ui", 11 * k), sub, "md")

    def _mini(self, d, box, k, info, spec, main, sub_s, T):
        x0, y0, x1, y1 = box
        ww = x1 - x0
        t = "%d 天 %s" % (info["days"], sub_s)
        f = K.fit_font(d, t, "bold", 34 * k * spec["size"], ww)
        T(((x0 + x1) / 2, (y0 + y1) / 2), t, f, main, "mm")


PLUGIN = {"id": "countdown", "name": "倒计时", "group": "信息", "version": "1.0",
          "description": "距离目标日期还有多久（支持已过去）", "icon": "timer", "styles": STYLES,
          "default_size": [420, 170], "backdrop_styles": [10]}
PluginClass = CountdownPlugin
