# 微信小程序跳转工具

一个用于生成微信小程序跳转链接的工具集，包含两个部分：

- **wechat_miniprogram_tool** — Windows 桌面客户端，PyQt5 界面，直接操作微信 API
- **wechat_miniprogram_api** — FastAPI 后端服务，支持 Web 界面和 HTTP 接口调用

---

## 功能

**桌面工具**
- 生成 URL Scheme（`weixin://dl/business/?t=xxx`）
- 生成 URL Link（`https://wxaurl.cn/xxx`，H5 可用）
- 调用微信 API 生成小程序码（无限制版）
- 本地生成二维码（不调用微信 API，任意链接转码）
- 支持正式版 / 体验版 / 开发版切换
- 一键复制、保存图片

**API 服务**
- Web 界面，浏览器直接使用
- REST 接口，方便程序调用
- 永久链接功能：将小程序参数存入 SQLite，生成永久有效的短链接
  - 手机微信访问：显示"打开小程序"按钮
  - PC 微信访问：显示二维码
- 支持 HTTPS（可配置 SSL 证书）
- Docker 部署

---

## 快速开始

### 桌面工具

```bash
cd wechat_miniprogram_tool
pip install -r requirements.txt
python main.py
```

启动后在界面填入小程序的 AppID 和 AppSecret，点击"连接验证"即可使用。

如果想打包成 exe：

```bash
build.bat
```

打包完成后在 `dist/` 目录找到可执行文件。

### API 服务

**直接运行**

```bash
cd wechat_miniprogram_api
pip install -r requirements.txt

# 复制配置文件
copy .env.example .env
# 编辑 .env，填入你的小程序 AppID 和 AppSecret

python main.py
```

访问 `http://localhost:8000` 打开 Web 界面。

**Docker 部署**

```bash
cd wechat_miniprogram_api
docker build -t wechat-miniprogram-api .
docker run -d -p 8000:8000 \
  -e WECHAT_APPS=wx你的AppID:你的AppSecret \
  wechat-miniprogram-api
```

**启用 HTTPS**

微信 URL Scheme 在某些场景下需要 HTTPS 回调，可以用项目自带的脚本生成自签名证书（仅测试用）：

```bash
python generate_ssl.py
```

然后在 `.env` 中配置证书路径，重启服务即可。

---

## 配置说明

### 桌面工具

编辑 `wechat_miniprogram_tool/config.py`：

```python
WECHAT_CONFIG = {
    "app_id": "你的AppID",
    "app_secret": "你的AppSecret",
}
```

也可以不改配置文件，直接在界面里填写。

### API 服务

复制 `.env.example` 为 `.env`，按需修改：

```env
# 多个小程序用逗号分隔
WECHAT_APPS=wxAppID1:AppSecret1,wxAppID2:AppSecret2

HOST=0.0.0.0
PORT=8000

# 可选，配置后启用 HTTPS
SSL_KEYFILE=./ssl/key.pem
SSL_CERTFILE=./ssl/cert.pem
```

---

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/scheme` | 生成 URL Scheme |
| POST | `/api/urllink` | 生成 URL Link |
| POST | `/api/permanent` | 生成永久链接 |
| GET | `/s/{sid}` | 永久链接跳转页面 |
| GET | `/jump` | 直接跳转（带参数） |

请求示例：

```bash
curl -X POST http://localhost:8000/api/scheme \
  -H "Content-Type: application/json" \
  -d '{"appid":"wx你的AppID","path":"pages/index/index","query":"id=1","expire_days":30}'
```

---

## 依赖

**桌面工具**
- Python 3.10+
- PyQt5
- qrcode + Pillow
- requests

**API 服务**
- Python 3.10+
- FastAPI + uvicorn
- requests
- python-dotenv

---

## 注意事项

- URL Scheme 和 URL Link 由微信官方限制，最长有效期 30 天
- 生成小程序码需要小程序已发布正式版（或对应版本）
- AppSecret 属于敏感信息，不要提交到公开仓库，`.env` 已在 `.gitignore` 中排除
- 永久链接功能依赖服务器持续运行，链接本身不过期，但每次访问时会重新调用微信 API 生成跳转链接

---

## License

MIT
