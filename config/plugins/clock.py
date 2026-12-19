# -*- coding: utf-8 -*-
"""示例插件：时钟（数字时间 + 日期），20 种风格（半透明 / 简笔画 / 纯字 / 少量实底）。
放到 user/plugins/clock.py 或从「插件市场」下载，即可在「添加图层」里出现。

这是一个可以直接抄的模板：只需导出 PLUGIN 字典 + PluginClass 类。
文字和线条的深浅随图层下方的画面自动取白 / 墨色（插件声明 adaptive，引擎把下方画面传进来）。
"""
import datetime

from PIL import ImageDraw

import kawaii as K
from plugin_core import Plugin

DW, DH = 360, 150
WEEK = "一二三四五六日"


def _s(name, card=None, align="center", sec=True, big=False, line=False, glow=False, icon=False, deco=None, scrim=None):
    return {"name": name, "card": card, "align": align, "sec": sec, "big": big, "line": line, "glow": glow,
            "icon": icon, "deco": deco, "scrim": scrim}


SPECS = [
    _s("纯字·自适应", None),                                     # 0  深浅随背景，带柔和投影
    _s("半透明·自适应", "auto"),                                  # 1
    _s("半透明·轻纱黑", "smoke"),                                 # 2
    _s("半透明·靛蓝", "indigo"),                                  # 3
    _s("胶囊·半透明", "pill", sec=False, line=True),              # 4
    _s("简笔·线框", "line"),                                      # 5
    _s("简笔·左线", "bar", align="left"),                         # 6
    _s("简笔·顶线", "topline", align="left"),                     # 7
    _s("简笔·底线", None, align="left", deco="underline"),        # 8
    _s("简笔·时钟图标", None, align="left", icon=True),           # 9
    _s("无秒·半透明", "auto", sec=False),                         # 10
    _s("大数字·毛玻璃", "blur", sec=False, big=True),             # 11
    _s("单行·纯字", None, line=True),                             # 12
    _s("渐隐·左侧", "scrim", align="left", scrim="left"),         # 13
    _s("霓虹", "dark", glow=True),                                # 14
    _s("毛玻璃·自适应", "blur"),                                   # 15
    _s("极简·纯字", None, align="right", sec=False, big=True),    # 16
    _s("信纸", "paper", align="left"),                            # 17
    _s("简笔·虚线框", "dash"),                                    # 18
    _s("大号·半透明", "auto", big=True),                          # 19
]
STYLES = [{"id": i, "name": s["name"]} for i, s in enumerate(SPECS)]


def spec_of(layer):
    return SPECS[min(max(int(getattr(layer, "style", 0) or 0), 0), len(SPECS) - 1)]


class ClockPlugin(Plugin):
    id = "clock"
    name = "时钟"
    group = "信息"
    version = "2.0"
    description = "数字时钟（时:分:秒 + 日期）"
    icon = "clock"
    styles = STYLES
    default_size = (360, 150)
    resizable = True
    backdrop_styles = (11, 15)         # 毛玻璃风格：引擎会把图层下方的画面截给 layer._backdrop
    adaptive = True                    # 文字 / 线条深浅随背景自动取

    def default_config(self):
        return {"seconds": True, "date": True}

    def settings_schema(self):
        return [{"key": "seconds", "label": "显示秒", "type": "bool"},
                {"key": "date", "label": "显示日期", "type": "bool"}]

    def tick_for(self, config, layer=None):
        # 显示秒的风格每秒刷新，其余每分钟（否则壁纸上的时间会停在上一次抓图的时刻）
        return "second" if (config.get("seconds", True) and spec_of(layer)["sec"]) else "minute"

    def render(self, layer, size, config):
        w, h = size
        spec = spec_of(layer)
        now = datetime.datetime.now()
        show_sec = bool(config.get("seconds", True)) and spec["sec"]
        show_date = bool(config.get("date", True)) and not spec["line"]
        k = K.scale_k(w, h, DW, DH)
        sk = K.widget_skin(w, h, spec["card"], None, spec["glow"], getattr(layer, "_backdrop", None),
                           k=k, scrim=spec.get("scrim"))
        card = sk.im
        d = ImageDraw.Draw(card)
        fg, fg2, ink = sk.fg, sk.fg2, sk.ink
        lw = max(1.4, sk.line or 1.6)

        def T(xy, t, f, fill, anchor="la"):
            K.draw_text(d, xy, t, f, fill, anchor, shadow=sk.shadow)

        def deco(fn):
            """画线条 / 图标：会生成新图，所以连 ImageDraw 一起换掉。"""
            nonlocal card, d
            card = fn(card)
            d = ImageDraw.Draw(card)

        pad = (16 if sk.photo else 12) * k
        x0, y0, x1, y1 = pad + sk.pad, pad + sk.pad, w - pad - sk.pad, h - pad - sk.pad
        ww, hh = x1 - x0, y1 - y0
        hh_s, mm_s = "%02d" % now.hour, "%02d" % now.minute
        ss_s = ":%02d" % now.second
        date_s = "%d年%d月%d日 星期%s" % (now.year, now.month, now.day, WEEK[now.weekday()])
        align = spec["align"]
        if spec["icon"]:
            # 时钟线稿图标在左边，时间在右边
            isz = 30 * k
            ic = K.icon("clock", max(8, int(isz)), tuple(ink)[:3])
            deco(lambda im: K.paste_icon(im, ic, (x0, (y0 + y1) / 2 - isz / 2), halo=sk.photo, light=sk.dark))
            x0 += isz + 14 * k
            ww = x1 - x0

        if spec["line"]:
            t = hh_s + ":" + mm_s + (ss_s if show_sec else "")
            f = K.fit_font(d, t, "bold", 22 * k, ww)
            T(((x0 + x1) / 2, (y0 + y1) / 2), t, f, fg, "mm")
            return card

        # 主时间行
        big = 2.0 if spec["big"] else 1.0
        f_time = K.font("bold", 46 * k * big)
        f_sec = K.font("bold", 22 * k * big)
        tw_main = K.text_w(d, hh_s + ":" + mm_s, f_time)
        tw = tw_main + (K.text_w(d, ss_s, f_sec) if show_sec else 0)
        while tw > ww and f_time.size > 14:            # 太宽就缩
            f_time = K.font("bold", f_time.size - 2)
            f_sec = K.font("bold", max(10, int(f_time.size * 0.48)))
            tw_main = K.text_w(d, hh_s + ":" + mm_s, f_time)
            tw = tw_main + (K.text_w(d, ss_s, f_sec) if show_sec else 0)
        time_cy = y0 + hh * 0.40 if show_date else (y0 + y1) / 2.0
        if align == "center":
            start_x = (x0 + x1) / 2.0 - tw / 2.0
        elif align == "right":
            start_x = x1 - tw
        else:
            start_x = x0
        T((start_x, time_cy), hh_s + ":" + mm_s, f_time, fg, "lm")
        if show_sec:
            T((start_x + tw_main + 2 * k, time_cy + 6 * k), ss_s, f_sec, fg2, "lm")
        if show_date:
            f_date = K.fit_font(d, date_s, "ui", 14 * k, ww)
            dan = {"center": "md", "left": "ld", "right": "rd"}[align]
            T(({"center": (x0 + x1) / 2, "left": x0, "right": x1}[align], y1), date_s, f_date, fg2, dan)
            if spec["deco"] == "underline":
                ux = {"center": (x0 + x1) / 2 - ww * 0.17, "left": x0, "right": x1 - ww * 0.34}[align]
                deco(lambda im: K.sketch_underline(im, ux, y1 + 6 * k, ww * 0.34, ink, lw, wobble=0.6, seed=2))
        return card


PLUGIN = {"id": "clock", "name": "时钟", "group": "信息", "version": "2.0",
          "description": "数字时钟（时:分:秒 + 日期）", "icon": "clock", "styles": STYLES,
          "default_size": [360, 150], "backdrop_styles": [11, 15]}
PluginClass = ClockPlugin
