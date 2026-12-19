# -*- coding: utf-8 -*-
"""倒计时插件：距离目标日期还有多久（目标已过则显示「已过去」），20 种风格。

- 目标日期 / 时间在右侧「插件设置」里填：YYYY-MM-DD 与 HH:MM
- 默认按分钟刷新壁纸；打开「精确到秒」后按秒刷新（插件通过 tick_for() 声明刷新频率）
- 风格分三族：半透明（auto / smoke / indigo / blur / scrim / pill）、简笔画（line / bar / topline）、纯字
- 文字和线条的深浅随图层下方的画面自动取白 / 墨色（插件声明 adaptive，引擎把下方画面传进来）
"""

import datetime

from PIL import ImageDraw

import kawaii as K
from plugin_core import Plugin

DW, DH = 420, 170


def _s(name, card=None, layout="big", accent=None, glow=False, center=False, size=1.0, title=True, scrim=None):
    return {"name": name, "card": card, "layout": layout, "accent": accent, "glow": glow,
            "center": center, "size": size, "title": title, "scrim": scrim}


SPECS = [
    _s("纯字·自适应", None, "big"),                              # 0  深浅随背景，带柔和投影
    _s("半透明·自适应", "auto", "big"),                          # 1
    _s("半透明·轻纱黑", "smoke", "big"),                         # 2
    _s("半透明·靛蓝", "indigo", "big"),                          # 3
    _s("翻页钟", "smoke", "flip"),                               # 4
    _s("胶囊·半透明", "pill", "inline"),                         # 5
    _s("简笔·线框", "line", "big"),                              # 6
    _s("简笔·左线", "bar", "big"),                               # 7
    _s("简笔·顶线", "topline", "big"),                           # 8
    _s("四格·半透明", "auto", "boxes"),                          # 9
    _s("毛玻璃", "blur", "big"),                                 # 10
    _s("极简单行", None, "inline"),                              # 11
    _s("大数字·纯字", None, "big", size=1.25, title=False),      # 12
    _s("渐隐·左侧", "scrim", "big", scrim="left"),               # 13
    _s("信纸", "paper", "big"),                                  # 14
    _s("霓虹", "dark", "big", glow=True),                        # 15
    _s("居中堆叠·半透明", "auto", "stack", center=True),          # 16
    _s("四格·轻纱黑", "smoke", "boxes"),                         # 17
    _s("四格·简笔线框", "line", "boxes"),                        # 18
    _s("迷你·纯字", None, "mini", size=0.8, title=False),        # 19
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
    version = "2.0"
    description = "距离目标日期还有多久（支持已过去）"
    icon = "timer"
    styles = STYLES
    default_size = (420, 170)
    resizable = True
    backdrop_styles = (10,)            # 毛玻璃风格：引擎会把图层下方的画面截给 layer._backdrop
    adaptive = True                    # 文字 / 线条深浅随背景自动取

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
        sk = K.widget_skin(w, h, spec["card"], spec["accent"], spec["glow"], getattr(layer, "_backdrop", None),
                           k=k, scrim=spec.get("scrim"))
        st = {"im": sk.im, "d": ImageDraw.Draw(sk.im)}

        def T(xy, t, f, fill, anchor="la"):
            K.draw_text(st["d"], xy, t, f, fill, anchor, shadow=sk.shadow)

        def deco(fn):
            """画线条：会生成新图，所以连 ImageDraw 一起换掉。"""
            st["im"] = fn(st["im"])
            st["d"] = ImageDraw.Draw(st["im"])

        pad = (16 if sk.photo else 12) * k
        x0, y0, x1, y1 = pad + sk.pad, pad + sk.pad, w - pad - sk.pad, h - pad - sk.pad
        show_sec = bool(config.get("seconds"))
        sub_s = ("%02d:%02d:%02d" % (info["h"], info["m"], info["s"]) if show_sec
                 else "%02d:%02d" % (info["h"], info["m"]))
        lay = spec["layout"]
        if lay == "big":
            self._big(st, (x0, y0, x1, y1), k, info, spec, sk, sub_s, T)
        elif lay == "inline":
            self._inline(st, (x0, y0, x1, y1), k, info, spec, sk, show_sec, T)
        elif lay in ("boxes", "flip"):
            self._boxes(st, (x0, y0, x1, y1), k, info, spec, sk, show_sec, T, deco, flip=(lay == "flip"))
        elif lay == "stack":
            self._stack(st, (x0, y0, x1, y1), k, info, spec, sk, sub_s, T)
        else:
            self._mini(st, (x0, y0, x1, y1), k, info, spec, sk, sub_s, T)
        return st["im"]

    def _big(self, st, box, k, info, spec, sk, sub_s, T):
        x0, y0, x1, y1 = box
        ww, hh = x1 - x0, y1 - y0
        center = spec["center"]
        size = spec["size"]
        days_s = str(info["days"])
        f_cap = K.fit_font(st["d"], info["cap"], "ui", 14 * k, ww * 0.55)
        f_big = K.fit_font(st["d"], days_s, "num", 60 * k * size, ww * (0.62 if not center else 0.72))
        f_unit = K.font("bold", 22 * k * size)
        f_sub = K.font("num", 21 * k * size)
        tw_num = K.text_w(st["d"], days_s, f_big)
        tw_unit = K.text_w(st["d"], "天", f_unit)
        total = tw_num + 6 * k + tw_unit
        top_h = 20 * k if spec["title"] else 0
        if spec["title"]:
            if center:
                T(((x0 + x1) / 2, y0), info["cap"], f_cap, sk.fg2, "ma")
            else:
                T((x0, y0), info["cap"], f_cap, sk.fg2, "la")
                T((x1, y0 + 2 * k), info["target"].strftime("%Y-%m-%d %H:%M"), K.font("ui", 11 * k), sk.fg2, "ra")
        cy = y0 + top_h + (hh - top_h) * 0.50
        bx = ((x0 + x1) / 2 - total / 2) if center else x0
        T((bx, cy - 4 * k), days_s, f_big, sk.fg, "lm")
        T((bx + tw_num + 6 * k, cy + 14 * k * size), "天", f_unit, sk.fg, "lm")
        if center:
            T(((x0 + x1) / 2, y1), sub_s, f_sub, sk.fg, "md")
        else:
            T((x1, y1), sub_s, f_sub, sk.fg, "rd")

    def _inline(self, st, box, k, info, spec, sk, show_sec, T):
        x0, y0, x1, y1 = box
        ww = x1 - x0
        t = "%s %d 天 %s" % (info["cap"], info["days"],
                             "%02d:%02d:%02d" % (info["h"], info["m"], info["s"])
                             if show_sec else "%02d:%02d" % (info["h"], info["m"]))
        f = K.fit_font(st["d"], t, "bold", 22 * k * spec["size"], ww)
        T(((x0 + x1) / 2, (y0 + y1) / 2), t, f, sk.fg, "mm")

    def _boxes(self, st, box, k, info, spec, sk, show_sec, T, deco, flip=False):
        x0, y0, x1, y1 = box
        ww, hh = x1 - x0, y1 - y0
        units = [("天", info["days"]), ("时", info["h"]), ("分", info["m"])]
        if show_sec:
            units.append(("秒", info["s"]))
        n = len(units)
        gap = 8 * k
        bw = (ww - gap * (n - 1)) / n
        lw = max(1.4, sk.line or 1.6)
        # 小方块：有半透明底子时用比底子略浅 / 略深一块的色块；直接压在画面上不画方块；简笔画只画线框
        if flip:
            tile = (255, 255, 255, 24)
        elif sk.glass:
            tile = (255, 255, 255, 30) if sk.dark else (0, 0, 0, 22)
        else:
            tile = None
        f_lab = K.font("ui", 12 * k)
        top = y0 + (20 * k if spec["title"] else 0)
        if spec["title"]:
            f_cap = K.fit_font(st["d"], info["cap"], "ui", 14 * k, ww * 0.55)
            if flip:
                T(((x0 + x1) / 2, y0), info["cap"], f_cap, sk.fg2, "ma")
            else:
                T((x0, y0), info["cap"], f_cap, sk.fg2, "la")
                T((x1, y0 + 2 * k), info["target"].strftime("%Y-%m-%d %H:%M"), K.font("ui", 11 * k), sk.fg2, "ra")
        th = (y1 - top) * (0.76 if not flip else 0.72)
        ty1 = top + th
        r = 10 * k
        for i, (lab, val) in enumerate(units):
            bx = x0 + i * (bw + gap)
            cx = bx + bw / 2
            val_s = str(val)
            if flip:
                st["d"].rounded_rectangle((bx, top, bx + bw, ty1), radius=r, fill=tile)
                mid = (top + ty1) / 2
                st["d"].line((bx + 2 * k, mid, bx + bw - 2 * k, mid), fill=(12, 15, 24, 200),
                             width=max(1, int(round(1.5 * k))))
                f_val = K.fit_font(st["d"], val_s, "num", 38 * k, bw - 12 * k)
                T((cx, mid), val_s, f_val, sk.fg, "mm")
                T((cx, y1), lab, f_lab, sk.fg2, "md")
                continue
            if sk.line:
                # 简笔画：几个手画的小方框
                deco(lambda im, bx=bx, top=top, bw=bw, ty1=ty1, i=i: K.sketch_rect(
                    im, (bx + lw / 2, top + lw / 2, bx + bw - lw / 2, ty1 - lw / 2), sk.ink, lw * 0.9,
                    radius=r, wobble=max(0.3, bw * 0.006), seed=i * 7 + 1))
            elif tile is not None:
                st["d"].rounded_rectangle((bx, top, bx + bw, ty1), radius=r, fill=tile)
            f_val = K.fit_font(st["d"], val_s, "num", 34 * k, bw - 14 * k)
            T((cx, top + th * 0.42), val_s, f_val, sk.fg, "mm")
            T((cx, ty1 - 6 * k), lab, f_lab, sk.fg2, "md")

    def _stack(self, st, box, k, info, spec, sk, sub_s, T):
        x0, y0, x1, y1 = box
        ww, hh = x1 - x0, y1 - y0
        cx = (x0 + x1) / 2
        if spec["title"]:
            T((cx, y0), info["cap"], K.fit_font(st["d"], info["cap"], "ui", 14 * k, ww * 0.7), sk.fg2, "ma")
        days_s = str(info["days"])
        f_big = K.fit_font(st["d"], days_s, "num", 52 * k * spec["size"], ww * 0.8)
        cy = y0 + hh * 0.44
        T((cx, cy), days_s, f_big, sk.fg, "mm")
        T((cx, cy + 34 * k), "天 · " + sub_s, K.font("bold", 16 * k), sk.fg, "ma")
        T((cx, y1), info["target"].strftime("%Y-%m-%d %H:%M"), K.font("ui", 11 * k), sk.fg2, "md")

    def _mini(self, st, box, k, info, spec, sk, sub_s, T):
        x0, y0, x1, y1 = box
        ww = x1 - x0
        t = "%d 天 %s" % (info["days"], sub_s)
        f = K.fit_font(st["d"], t, "bold", 34 * k * spec["size"], ww)
        T(((x0 + x1) / 2, (y0 + y1) / 2), t, f, sk.fg, "mm")


PLUGIN = {"id": "countdown", "name": "倒计时", "group": "信息", "version": "2.0",
          "description": "距离目标日期还有多久（支持已过去）", "icon": "timer", "styles": STYLES,
          "default_size": [420, 170], "backdrop_styles": [10]}
PluginClass = CountdownPlugin
