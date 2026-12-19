# 直播源接入规范（给 AI / 维护者）

新增一个摄像头源，只需在 `config/sources.json` 的 `sources` 数组里加一个对象，**无需改软件、无需重新打包 exe**。

## 基本流程

1. 找一个**免费、无需登录**的摄像头快照 URL（直接返回 JPG/PNG/WebP 图片）
2. 用浏览器或 curl 验证该 URL 现在能返回图片、且图片会随时间更新
3. 在 `config/sources.json` 追加一条记录
4. 提交后，软件启动时会自动拉取新清单、下载新地点预览、出现在列表里

## 字段定义

```jsonc
{
  "id": "xxx_unique_id",        // 必填，英文/数字/下划线，全局唯一，不要改（改了等于新源）
  "name": "显示名称",            // 必填，列表里显示的名字
  "group": "分组名",             // 必填，见下方现有分组
  "res": "1920x1080",           // 可选，仅用于列表展示的分辨率标签
  "interval": 60,               // 可选，刷新间隔秒数，默认 45；不要小于源本身的更新频率
  "kind": "direct",             // 必填，抓取方式，见下方
  "lat": 35.0, "lon": 139.0,    // 可选，该地点的经纬度，用于显示当地天气
  "url": "https://...",         // kind=direct 时必填，图片直链
  "referer": "https://...",     // 可选，某些站点需要带 Referer 才给图
  "n": 18,                      // kind=fujiyama 时必填，摄像头编号
  "cid": "7CDDE...",            // kind=wn_ts / wn_page 时必填，Weathernews 摄像头 ID
  "region": "kanto",            // kind=wn_ts / wn_page 时必填，如 kanto/chubu/kinki
  "pref": "tokyo"               // kind=wn_ts / wn_page 时必填，如 tokyo/osaka/shizuoka
}
```

## kind 取值

| kind | 含义 | 需要的额外字段 |
|---|---|---|
| `direct` | 图片直链，GET 即返回图片 | `url`，可选 `referer` / `timeout` |
| `fujiyama` | fujiyama.tv 摄像头 | `n`（摄像头编号） |
| `wn_ts` | Weathernews 按时间戳规律取图 | `cid` / `region` / `pref` |
| `wn_page` | Weathernews 从详情页解析最新图地址 | `cid` / `region` / `pref` |

**优先用 `direct`**：只要能拿到一个稳定的图片直链，就用它，`fujiyama`/`wn_*` 是给那两个特殊站点准备的专用解析器。

## 现有分组（尽量复用）

`富士山`、`东京`、`横滨・镰仓`、`京都・大阪`、`其他城市`、`伦敦`、`欧洲`、`美国・加拿大`

需要新分组也可以直接写，软件会自动出现在菜单里。

## 验证清单（提交前必做）

1. **返回的是图片**：响应 `Content-Type` 是 `image/jpeg|png|webp`，且文件头是 JPG(`FFD8FF`)/PNG(`89504E47`)/WebP(`RIFF....WEBP`)
2. **会更新**：间隔 1–2 分钟抓两次，MD5 应不同（或 `Last-Modified` 变化）。静止不动的图不要收
3. **免费公开**：不需要登录/Cookie/付费
4. **域名白名单**：如果是 `direct` 且走加速节点，新域名必须加到 Cloudflare Pages 函数 `cf-pages/functions/img.js` 的 `ALLOWED_HOSTS`，否则加速通道会 403（直连不受影响）
5. **经纬度**：尽量填，这样能显示直播地天气；没有就留空

## 加速节点说明

- 加速地址：`https://livewallpaper-proxy.pages.dev/img?u=<URL编码后的图片地址>&r=<可选Referer>`
- 客户端抓取顺序：直连（5 秒快速失败）→ 加速节点 → 系统代理
- 新增源域名后需要更新 `img.js` 的白名单并重新部署：
  `wrangler pages deploy cf-pages --project-name=livewallpaper-proxy --branch=main`

## 软件更新入口

`config/version.json` 里：

- `version`：语义化版本号，比客户端内置版本新时托盘提示「有新版本」
- `download`：exe 下载地址（建议用 GitHub Releases 附件）
- `sha256`：可选，下载后校验
- `changelog`：更新说明数组

发布新 exe 时：把 exe 作为 Release 附件上传 → 更新 `version.json` 的 `version`/`download`/`sha256`/`changelog` → 提交。
