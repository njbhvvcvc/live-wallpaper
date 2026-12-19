# 插件规范（给 AI / 维护者）

插件是画布里的一个图层。新增插件 = 在 `config/plugins/` 放一个 `.py` 文件 + 在 `config/plugins.json` 加一条目录记录，**无需改软件、无需重新打包 exe**。用户在「画布编辑器 → 插件市场」点下载即可出现在「添加图层」里。

示例插件：[`config/plugins/clock.py`](plugins/clock.py)（时钟，20 种风格）、[`config/plugins/countdown.py`](plugins/countdown.py)（倒计时，带 `tick_for` 定时刷新）。

## 文件结构

一个插件就是一个独立的 `.py` 文件，必须导出两个名字：

```python
import kawaii as K
from plugin_core import Plugin

class MyPlugin(Plugin):
    id = "my_plugin"          # 唯一英文 id，小写+下划线
    name = "我的插件"
    group = "信息"            # 背景源 / 信息 / 工具 / 自定义
    version = "1.0"
    description = "一句话说明"
    icon = "clock"            # kawaii.icon 里的图标名：clock/camera/image/video/sun/calendar/quote/text/layers/search/settings...
    styles = [{"id": 0, "name": "纯字"}, {"id": 1, "name": "卡片"}, ...]   # 建议 20 种
    default_size = (360, 150)
    resizable = True
    backdrop_styles = ()      # 需要毛玻璃底图的风格序号（引擎会把图层下方的画面截给 layer._backdrop）

    def default_config(self):
        return {"text": "你好"}

    def settings_schema(self):
        return [{"key": "text", "label": "内容", "type": "text"}]

    def tick_for(self, config, layer=None):
        return None            # 需要每秒/每分钟刷新就返回 "second" / "minute"（倒计时、时钟）

    def render(self, layer, size, config):
        w, h = size
        card, fg, fg2, stroke, s = K.widget_card(w, h, "glass", None, False, getattr(layer, "_backdrop", None))
        d = ImageDraw.Draw(card)
        K.draw_text(d, (w / 2, h / 2), config.get("text", ""), K.font("bold", 28), fg, "mm")
        return card             # 返回 RGBA 图，尺寸必须等于 (w, h)

PLUGIN = {"id": "my_plugin", "name": "我的插件", "group": "信息", "version": "1.0",
          "description": "一句话说明", "icon": "clock", "styles": [...],
          "default_size": [360, 150], "backdrop_styles": []}
PluginClass = MyPlugin
```

## 规则

1. **只依赖软件自带的模块**：`PIL`（Image / ImageDraw / ImageFilter）、`kawaii as K`、`plugin_core`（`Plugin` 基类）、Python 标准库，以及 `sources` / `weather`（只读数据）。**不要 import numpy**（exe 没打包它）。
2. **`render()` 必须快且不联网**：壁纸每次刷新都会调用它。联网请开后台线程取好数据缓存到 `self.ctx.user_dir`，取到后调用 `self.ctx.layers_changed()` 让主程序重合成。
3. **字号随图层缩放**：用 `k = K.scale_k(w, h, 设计宽, 设计高)` 缩放字号和边距，这样用户拉伸图层时文字不会太大或太小。
4. **支持 20 种风格**：`styles` 列出 20 个名字，`render()` 里用 `SPECS[min(max(int(layer.style or 0), 0), 19)]` 取配置；风格要肉眼可辨（底色、卡片、描边、对齐、字号、装饰……）。
5. **毛玻璃风格**：把风格序号写进 `backdrop_styles`，`render()` 里把 `layer._backdrop` 传给 `K.widget_card(..., "blur", ..., backdrop)`。
6. **可调设置**：`settings_schema()` 返回列表，编辑器自动生成控件。支持的 `type`：
   - `text` 单行文字 / `multiline` 多行文字
   - `bool` 开关
   - `choice` 下拉（带 `"options": [("value", "显示名"), ...]`，可加 `"search": True` 变成可搜索下拉）
   - `segment` 分段按钮（`"options"` 同上，选项少时用）
   - `int` 数字（可带 `"min"` / `"max"`）
   - `file` 选文件（带 `"filetypes": [("说明", "*.png *.jpg")]`）
7. **不要保存文件到插件目录**；要缓存就放 `self.ctx.user_dir`。
8. **时效性插件（时钟 / 倒计时）**：覆盖 `tick_for(self, config, layer=None)`，返回 `"second"` 或 `"minute"`（`layer` 是当前图层，可以按风格 `layer.style` 决定，比如时钟的「无秒数」风格只要 `"minute"`）；主程序和编辑器会按这个频率重新合成（画布缓存会自动按秒/分钟分桶失效，每秒刷新时壁纸用不广播的方式静默更新）。`render()` 里直接用 `datetime.datetime.now()` 取当前时间即可。不覆盖的话，插件只会在每次抓到新画面时刷新——时钟就会停在旧时刻。
9. **`layer` 可用字段**：`layer.style`、`layer._draft`（拖动中为 True，可返回更快的近似图）、`layer._backdrop`、`layer.name`。
10. **`ctx`（`self.ctx`）可用接口**：
   - `ctx.current_source_id` — 当前壁纸地点 id
   - `ctx.get_frame_image(sid)` — 取某地点的全屏画面（PIL RGB），没有则返回 None 并自动后台去取
   - `ctx.request_frame(sid)` — 主动登记一个额外摄像头地点（主程序每 60 秒后台刷新）
   - `ctx.video_poster(path)` — 取视频首帧（没有则返回 None 并后台抽取）
   - `ctx.local_weather` / `ctx.local_place` / `ctx.cam_weather` — 天气数据（见 `plugins/weather.py`）
   - `ctx.user_dir` — 可写的用户数据目录
   - `ctx.layers_changed()` — 通知主程序「有变化，请重新合成壁纸」

## 目录登记（`config/plugins.json`）

```jsonc
{
  "version": 2,
  "plugins": [
    {"id": "clock", "name": "时钟", "group": "信息", "description": "数字时钟（时:分:秒 + 日期）",
     "file": "clock.py", "version": "1.0",
     "url": "https://njbhvvcvc.github.io/live-wallpaper/config/plugins/clock.py"}
  ]
}
```

- `builtin: true` 的是软件内置插件，不用列 `url`；用户已装的内置插件在列表里显示「内置」，不能删除。
- 非内置插件必须有 `file`（或 `url`），软件会下载到 `user/plugins/<id>.py`；用户在「插件市场」里也可以删除已安装的插件（文件被删、图层保留为占位，重新下载即恢复）。
- `id` 不能和内置插件（camera / picture / video / weather / calendar / quote / text）重名。

## 验证清单（提交前必做）

1. 用真实插件管理器加载：`plugin_core.PluginManager(ctx).load_file(path)` 返回的实例 `id/name/styles` 正确
2. 20 种风格全部能渲染（用 `canvas.compose(..., ERROR_LOG=print)` 检查没有 `layer render failed`），且肉眼可辨
3. 用不同图层尺寸（如 200×80、800×400）渲染，文字不溢出、不重叠
4. 没有 `numpy`、没有第三方依赖、`render()` 里没有网络请求
5. `settings_schema()` 的每个 key 在 `default_config()` 里都有默认值

## 给 AI 的提示词模板

```
请为 live-wallpaper 项目写一个新插件 <名称>（id=<英文id>）：
按 docs/PLUGIN_SPEC.md 的单文件规范实现，导出 PLUGIN 字典和 PluginClass，
提供 20 种肉眼可辨的风格，settings_schema() 声明可调设置，
只使用 PIL / kawaii / plugin_core / 标准库（不要 numpy，render 不联网）。
把文件放到 config/plugins/<id>.py，并在 config/plugins.json 里登记。
```
