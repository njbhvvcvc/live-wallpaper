# -*- coding: utf-8 -*-
"""示例插件：时钟（数字时间 + 日期），20 种风格。放到 user/plugins/clock.py 即可在「添加图层」里出现。

这是一个可以直接抄的模板：只需导出 PLUGIN 字典 + PluginClass 类。
"""
import datetime

from PIL import ImageDraw

import kawaii as K
from plugin_core import Plugin

DW, DH = 360, 150

SPECS = [
    {"name": "纯白描边", "card": None, "accent": None, "align": "center", "stroke": True, "sec": True},
    {"name": "玻璃卡片", "card": "glass", "accent": None, "align": "left", "stroke": False, "sec": True},
    {"name": "深色玻璃", "card": "dark", "accent": None, "align": "left", "stroke": False, "sec": True},
    {"name": "靛蓝实底", "card": "primary", "accent": None, "align": "center", "stroke": False, "sec": True},
    {"name": "胶囊", "card": "pill", "accent": None, "align": "center", "stroke": False, "sec": False},
    {"name": "描边框", "card": "outline", "accent": None, "align": "center", "stroke": True, "sec": True},
    {"name": "左侧色条", "card": "glass", "accent": "left", "align": "left", "stroke": False, "sec": True},
    {"name": "顶部色条", "card": "glass", "accent": "top", "align": "left", "stroke": False, "sec": True},
    {"name": "底部色条", "card": "glass", "accent": "bottom", "align": "left", "stroke": False, "sec": True},
    {"name": "无秒数", "card": None, "accent": None, "align": "center", "stroke": True, "sec": False},
    {"name": "大数字卡", "card": "glass", "accent": None, "align": "center", "stroke": False, "sec": False, "big": True},
    {"name": "单行描边", "card": None, "accent": None, "align": "center", "stroke": True, "sec": True, "line": True},
    {"name": "渐变卡片", "card": "gradient", "accent": None, "align": "center", "stroke": False, "sec": True},
    {"name": "霓虹", "card": "dark", "accent": None, "align": "center", "stroke": False, "sec": True, "glow": True},
    {"name": "极简", "card": None, "accent": None, "align": "right", "stroke": True, "sec": False, "big": True},
    {"name": "毛玻璃", "card": "blur", "accent": None, "align": "left", "stroke": False, "sec": True},
    {"name": "信纸", "card": "paper", "accent": None, "align": "left", "stroke": False, "sec": True},
    {"name": "左对齐无底", "card": None, "accent": None, "align": "left", "stroke": True, "sec": True},
    {"name": "大号居中", "card": "glass", "accent": None, "align": "center", "stroke": False, "sec": True, "big": True},
    {"name": "紧凑", "card": "pill", "accent": None, "align": "center", "stroke": False, "sec": True, "line": True},
]
STYLES = [{"id": i, "name": s["name"]} for i, s in enumerate(SPECS)]

WEEK = "一二三四五六日"


class ClockPlugin(Plugin):
    id = "clock"
    name = "时钟"
    group = "信息"
    version = "1.1"
    description = "数字时钟（时:分:秒 + 日期）"
    icon = "clock"
    styles = STYLES
    default_size = (360, 150)
    resizable = True
    backdrop_styles = (15,)          # 第 15 种风格是毛玻璃：引擎会把图层下方的画面截给 layer._backdrop

    def default_config(self):
        return {"seconds": True, "date": True}

    def settings_schema(self):
        return [{"key": "seconds", "label": "显示秒", "type": "bool"},
                {"key": "date", "label": "显示日期", "type": "bool"}]

    def tick_for(self, config, layer=None):
        # 显示秒的风格每秒刷新，其余每分钟（否则壁纸上的时间会停在 上一次抓图 的时刻）
        spec = SPECS[min(max(int(getattr(layer, "style", 0) or 0), 0), len(SPECS) - 1)]
        return "second" if (config.get("seconds", True) and spec["sec"]) else "minute"

    def render(self, layer, size, config):
        w, h = size
        spec = SPECS[min(max(int(layer.style or 0), 0), len(SPECS) - 1)]
        now = datetime.datetime.now()
        show_sec = bool(config.get("seconds", True)) and spec["sec"]
        show_date = bool(config.get("date", True)) and not spec.get("line")
        k = K.scale_k(w, h, DW, DH)
        card, fg, fg2, stroke, s = K.widget_card(w, h, spec["card"], spec["accent"], spec.get("glow", False),
                                                 getattr(layer, "_backdrop", None))
        d = ImageDraw.Draw(card)
        sw = max(1, int(round(2.4 * k))) if (stroke or spec["stroke"]) else 0
        sf = (0, 0, 0, 165) if sw else None
        on_photo = spec["card"] in (None, "outline")
        main = (255, 255, 255, 246) if on_photo else fg
        sub = (232, 238, 255, 226) if on_photo else fg2

        def T(xy, t, f, fill, anchor="la"):
            K.draw_text(d, xy, t, f, fill, anchor, sw, sf)

        pad = (16 if on_photo else 12) * k
        x0, y0, x1, y1 = pad + s, pad + s, w - pad - s, h - pad - s
        ww, hh = x1 - x0, y1 - y0
        hh_s = "%02d" % now.hour
        mm_s = "%02d" % now.minute
        ss_s = ":%02d" % now.second
        date_s = "%d年%d月%d日 星期%s" % (now.year, now.month, now.day, WEEK[now.weekday()])

        if spec.get("line"):
            t = hh_s + ":" + mm_s + (ss_s if show_sec else "")
            f = K.fit_font(d, t, "bold", 22 * k, ww)
            T(((x0 + x1) / 2, (y0 + y1) / 2), t, f, main, "mm")
            return card

        # 主时间行
        big = 2.1 if spec.get("big") else 1.0
        f_time = K.font("bold", 46 * k * big)
        tw = K.text_w(d, hh_s + ":" + mm_s, f_time) + (K.text_w(d, ss_s, K.font("bold", 22 * k * big)) if show_sec else 0)
        # 太宽就缩
        while tw > ww and f_time.size > 14:
            f_time = K.font("bold", f_time.size - 2)
            tw = K.text_w(d, hh_s + ":" + mm_s, f_time) + (K.text_w(d, ss_s, K.font("bold", 22 * k * big)) if show_sec else 0)
        if show_date:
            time_cy = y0 + hh * 0.38
        else:
            time_cy = (y0 + y1) / 2.0
        align = spec["align"]
        if align == "center":
            start_x = (x0 + x1) / 2.0 - tw / 2.0
            anchor = "lm"
        elif align == "right":
            start_x = x1 - tw
            anchor = "lm"
        else:
            start_x = x0
            anchor = "lm"
        T((start_x, time_cy), hh_s + ":" + mm_s, f_time, main, anchor)
        if show_sec:
            f_sec = K.font("bold", 22 * k * big)
            T((start_x + K.text_w(d, hh_s + ":" + mm_s, f_time) + 2 * k, time_cy + 6 * k), ss_s, f_sec, sub, anchor)
        if show_date:
            f_date = K.fit_font(d, date_s, "ui", 14 * k, ww)
            if align == "center":
                T(((x0 + x1) / 2.0, y1), date_s, f_date, sub, "md")
            elif align == "right":
                T((x1, y1), date_s, f_date, sub, "rd")
            else:
                T((x0, y1), date_s, f_date, sub, "ld")
        return card


PLUGIN = {"id": "clock", "name": "时钟", "group": "信息", "version": "1.1",
          "description": "数字时钟（时:分:秒 + 日期）", "icon": "clock", "styles": STYLES,
          "default_size": [360, 150], "backdrop_styles": [15]}
PluginClass = ClockPlugin
