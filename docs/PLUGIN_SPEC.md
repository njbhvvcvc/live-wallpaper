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
    styles = [{"id": 0, "name": "纯字·自适应"}, {"id": 1, "name": "半透明·自适应"}, ...]   # 建议 20 种
    default_size = (360, 150)
    resizable = True
    backdrop_styles = ()      # 需要毛玻璃底图的风格序号（引擎会把图层下方的画面截给 layer._backdrop）
    adaptive = True           # True = 配色随背景明暗自动取（引擎总是提供 layer._backdrop，缓存按图层位置区分）

    def default_config(self):
        return {"text": "你好"}

    def settings_schema(self):
        return [{"key": "text", "label": "内容", "type": "text"}]

    def tick_for(self, config, layer=None):
        return None            # 需要每秒/每分钟刷新就返回 "second" / "minute"（倒计时、时钟）

    def render(self, layer, size, config):
        w, h = size
        k = K.scale_k(w, h, 360, 150)
        sk = K.widget_skin(w, h, "auto", None, False, getattr(layer, "_backdrop", None), k=k)
        d = ImageDraw.Draw(sk.im)
        K.draw_text(d, (w / 2, h / 2), config.get("text", ""), K.font("bold", 28 * k), sk.fg, "mm", shadow=sk.shadow)
        return sk.im            # 返回 RGBA 图，尺寸必须等于 (w, h)

PLUGIN = {"id": "my_plugin", "name": "我的插件", "group": "信息", "version": "1.0",
          "description": "一句话说明", "icon": "clock", "styles": [...],
          "default_size": [360, 150], "backdrop_styles": []}
PluginClass = MyPlugin
```

## 背景自适应（v1.3）

壁纸的背景是实时照片：同一套小组件压在夜景上要浅色字，压在雪景上要深色字。插件声明 `adaptive = True` 后，引擎在每次渲染前把**图层正下方的画面**截好放进 `layer._backdrop`（PIL RGB），并按 `(x, y)` 计入缓存键——图层挪到亮处 / 暗处会自动重画。

`K.widget_skin(w, h, kind=None, accent=None, glow=False, backdrop=None, radius=None, k=1.0, scrim=None, seed=0)` 一次返回一个 `Skin`（命名元组）：

| 字段 | 含义 |
| --- | --- |
| `im` | 已经画好底 / 线框的 RGBA 图（尺寸 `w × h`），插件在上面接着画字 |
| `fg` / `fg2` | 主 / 次文字色（深背景白、亮背景墨色，已带合适透明度） |
| `stroke` | 文字是否建议描边（兼容旧插件；新代码用 `shadow`） |
| `pad` | 内容内缩（线框 / 角标 / 左线等会占用边距） |
| `accent` / `on_accent` | 高亮块颜色（今日圆点、选中胶囊）及其上的文字色 |
| `ink` | 简笔画线条色（深背景白线、亮背景墨线） |
| `lum` | 下方画面平均亮度 0–255（没有画面为 `None`） |
| `dark` | 下方画面是否偏暗（`lum < 150`） |
| `shadow` | 文字投影方式：`"dark"`（深背景暗影）/ `"light"`（亮背景白晕）/ `None`（有底子、不需要） |
| `photo` | 文字是否直接压在照片上（没有底子） |
| `line` | 简笔画线条宽度（非简笔画为 0） |
| `glass` | 是否有半透明底子（`auto / smoke / indigo / blur / veil / pill / scrim`） |

`kind` 可选值：

- **半透明**：`auto`（按亮度自动暗玻璃 / 奶白玻璃）、`smoke`（轻纱黑）、`indigo`（靛蓝）、`blur`（毛玻璃，把 `backdrop` 模糊后垫底）、`veil`（轻纱白）、`pill`（胶囊）、`scrim`（渐隐，`scrim="top|bottom|left|right"` 指定方向）
- **简笔画**：`line`（手绘线框）、`corners`（四角角标）、`dash`（虚线框）、`bar`（左线）、`topline`（顶线）——线宽和颜色自动取 `ink`，底下只垫一层极淡的 wash
- **纯字**：`None`（无底，靠 `shadow` 的柔和投影 / 白晕托住）
- **实底（旧风格）**：`glass` / `dark` / `primary` / `gradient` / `paper`

配套工具（都在 `kawaii as K`）：

- `K.draw_text(d, xy, s, f, fill, anchor="la", shadow=sk.shadow)` — 带柔和投影 / 白晕的文字；投影只在文字四周一小块区域做高斯模糊，几十个字的卡片也很快
- `K.sketch_rect / sketch_ellipse / sketch_circle / sketch_corners / sketch_underline / sketch_quotes` — 手绘单线装饰（内部 3 倍超采样 + 轻微抖动）
- `K.mono_lines(im, paths, color, width, closed=False)` — 任意折线画成圆头单线（先画线会生成新图，记得重建 `ImageDraw`）
- `K.icon(name, size, color)` + `K.paste_icon(card, ic, xy, halo=sk.photo, light=sk.dark)` — 单线图标；`halo=True` 给压在照片上的图标垫柔光（浅色图标垫暗晕、深色图标垫白晕）
- `K.widget_card(...)` 仍然可用（等价于 `widget_skin(...)` 的前 5 个返回值），老插件不用改

## 规则

1. **只依赖软件自带的模块**：`PIL`（Image / ImageDraw / ImageFilter）、`kawaii as K`、`plugin_core`（`Plugin` 基类）、Python 标准库，以及 `sources` / `weather`（只读数据）。**不要 import numpy**（exe 没打包它）。
2. **`render()` 必须快且不联网**：壁纸每次刷新都会调用它。联网请开后台线程取好数据缓存到 `self.ctx.user_dir`，取到后调用 `self.ctx.layers_changed()` 让主程序重合成。
3. **字号随图层缩放**：用 `k = K.scale_k(w, h, 设计宽, 设计高)` 缩放字号和边距，这样用户拉伸图层时文字不会太大或太小。
4. **支持 20 种风格**：`styles` 列出 20 个名字，`render()` 里用 `SPECS[min(max(int(layer.style or 0), 0), 19)]` 取配置；风格要肉眼可辨（底色、卡片、描边、对齐、字号、装饰……）。建议至少覆盖半透明（`auto / smoke / indigo / blur / scrim`）和简笔画（`line / bar / corners / dash`）两族，再加几种纯字。
5. **毛玻璃 / 自适应风格**：把毛玻璃风格序号写进 `backdrop_styles`；声明 `adaptive = True` 后 `layer._backdrop` 永远可用（不管风格序号在不在 `backdrop_styles` 里）。
6. **可调设置**：`settings_schema()` 返回列表，编辑器自动生成控件。支持的 `type`：
   - `text` 单行文字 / `multiline` 多行文字
   - `bool` 开关
   - `choice` 下拉（带 `"options": [("value", "显示名"), ...]`，可加 `"search": True` 变成可搜索下拉）
   - `segment` 分段按钮（`"options"` 同上，选项少时用）
   - `int` 数字（可带 `"min"` / `"max"`）
   - `file` 选文件（带 `"filetypes": [("说明", "*.png *.jpg")]`）
7. **不要保存文件到插件目录**；要缓存就放 `self.ctx.user_dir`。
8. **时效性插件（时钟 / 倒计时 / 每日诗句）**：覆盖 `tick_for(self, config, layer=None)`，返回 `"second"` 或 `"minute"`（`layer` 是当前图层，可以按风格 `layer.style` 决定，比如时钟的「无秒数」风格只要 `"minute"`）；主程序和编辑器会按这个频率重新合成（画布缓存会自动按秒/分钟分桶失效，每秒刷新时壁纸用不广播的方式静默更新，并贴着整秒触发）。`render()` 里直接用 `datetime.datetime.now()` 取当前时间即可。不覆盖的话，插件只会在每次抓到新画面时刷新——时钟就会停在旧时刻。内置的「每日诗句」插件就是返回 `"minute"` 的例子：每分钟检查一次是否过了用户设置的每日刷新时间（`refresh_time`），到点自动换内容。
9. **`layer` 可用字段**：`layer.style`、`layer._draft`（拖动中为 True，可返回更快的近似图）、`layer._backdrop`（下方画面，PIL RGB 或 None）、`layer.name`。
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
3. 在深色（夜景）、亮色（雪景）和中间调三种背景下分别渲染一遍，确认文字 / 线条都看得清；声明了 `adaptive` 的插件，深色底和亮色底上 `fg` 应自动取白 / 墨色
4. 用不同图层尺寸（如 200×80、800×400）渲染，文字不溢出、不重叠
5. 没有 `numpy`、没有第三方依赖、`render()` 里没有网络请求
6. `settings_schema()` 的每个 key 在 `default_config()` 里都有默认值

## 给 AI 的提示词模板

```
请为 live-wallpaper 项目写一个新插件 <名称>（id=<英文id>）：
按 docs/PLUGIN_SPEC.md 的单文件规范实现，导出 PLUGIN 字典和 PluginClass，
render(layer, size, config) 返回 RGBA 图，提供 20 种肉眼可辨的风格，
settings_schema() 声明可调设置，字号随图层尺寸缩放（K.scale_k）。
声明 adaptive = True，用 K.widget_skin(...) 取随背景明暗自动切换的配色，
风格至少覆盖半透明（auto / smoke / indigo / blur / scrim）和简笔画（line / bar / corners）两族。
只使用 PIL / kawaii / plugin_core / 标准库（不要 numpy，render 不联网）。
把文件放到 config/plugins/<id>.py，并在 config/plugins.json 里登记。
```
