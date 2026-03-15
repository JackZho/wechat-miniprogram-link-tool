"""
微信小程序跳转 API 服务
POST /api/scheme - 生成 URL Scheme
POST /api/urllink - 生成 URL Link (H5)
GET /jump - 跳转页面
"""
import os
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

from wechat_service import WeChatTokenManager, WeChatMiniProgramService
from database import LinkDatabase

# 加载环境变量
load_dotenv()


app = FastAPI(title="微信小程序跳转API", version="1.0.0")

# 链接数据库
link_db = LinkDatabase()

# 静态文件
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# 初始化服务
token_manager = WeChatTokenManager()
wechat_service = WeChatMiniProgramService(token_manager)

# 从环境变量加载小程序配置
def load_apps():
    apps_str = os.getenv("WECHAT_APPS", "")
    if apps_str:
        for item in apps_str.split(","):
            if ":" in item:
                app_id, secret = item.strip().split(":", 1)
                token_manager.register_app(app_id.strip(), secret.strip())
                print(f"已注册小程序: {app_id}")

load_apps()


class SchemeRequest(BaseModel):
    """URL Scheme 请求"""
    appid: str
    path: str = ""
    query: str = ""
    env_version: str = "release"  # release/trial/develop
    expire_days: int = 30


class UrlLinkRequest(BaseModel):
    """URL Link 请求"""
    appid: str
    path: str = ""
    query: str = ""
    env_version: str = "release"
    expire_days: int = 30


class PermanentLinkRequest(BaseModel):
    """永久链接请求"""
    appid: str
    path: str = ""
    query: str = ""
    env_version: str = "release"
    title: str = ""  # 小程序名称（可选，用于显示）


class LinkResponse(BaseModel):
    """链接响应"""
    success: bool
    link: Optional[str] = None
    error: Optional[str] = None


class PermanentLinkResponse(BaseModel):
    """永久链接响应"""
    success: bool
    sid: Optional[str] = None
    link: Optional[str] = None
    error: Optional[str] = None


@app.post("/api/scheme", response_model=LinkResponse)
async def create_scheme(req: SchemeRequest):
    """
    生成 URL Scheme
    
    返回 weixin://dl/business/?t=xxx 格式链接
    点击可直接唤起微信跳转小程序
    """
    try:
        result = wechat_service.generate_url_scheme(
            app_id=req.appid,
            path=req.path,
            query=req.query,
            env_version=req.env_version,
            expire_interval=req.expire_days
        )
        return LinkResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/urllink", response_model=LinkResponse)
async def create_urllink(req: UrlLinkRequest):
    """
    生成 URL Link (H5链接)
    
    返回 https://wxaurl.cn/xxx 格式链接
    浏览器访问可跳转小程序
    """
    try:
        result = wechat_service.generate_url_link(
            app_id=req.appid,
            path=req.path,
            query=req.query,
            env_version=req.env_version,
            expire_interval=req.expire_days
        )
        return LinkResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/jump", response_class=HTMLResponse)
async def jump_page(
    appid: str = Query(..., description="小程序AppID"),
    path: str = Query("", description="页面路径"),
    query: str = Query("", description="页面参数"),
    env: str = Query("release", description="版本: release/trial/develop")
):
    """
    跳转页面 - 访问此链接自动跳转到小程序
    
    示例: /jump?appid=wx123&path=pages/index/index&query=id=1
    """
    try:
        # 生成 URL Scheme
        result = wechat_service.generate_url_scheme(
            app_id=appid,
            path=path,
            query=query,
            env_version=env,
            expire_interval=1
        )
        
        if not result["success"]:
            return HTMLResponse(f"""
            <!DOCTYPE html>
            <html>
            <head><meta charset="utf-8"><title>错误</title></head>
            <body style="text-align:center;padding:50px;">
                <h2>生成链接失败</h2>
                <p>{result.get('error', '未知错误')}</p>
            </body>
            </html>
            """, status_code=400)
        
        scheme_link = result["link"]
        
        # 同时生成 URL Link 作为备用
        urllink_result = wechat_service.generate_url_link(
            app_id=appid,
            path=path,
            query=query,
            env_version=env,
            expire_interval=1
        )
        url_link = urllink_result.get("link", "") if urllink_result["success"] else ""
        
        # 返回跳转页面
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>正在跳转到小程序...</title>
            <style>
                body {{
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    min-height: 100vh;
                    margin: 0;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                }}
                .container {{
                    text-align: center;
                    background: white;
                    padding: 40px;
                    border-radius: 16px;
                    box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                    max-width: 400px;
                }}
                h2 {{ color: #333; margin-bottom: 20px; }}
                p {{ color: #666; margin: 15px 0; }}
                .btn {{
                    display: inline-block;
                    padding: 14px 40px;
                    background: #07c160;
                    color: white;
                    text-decoration: none;
                    border-radius: 8px;
                    font-size: 16px;
                    margin: 10px;
                    transition: transform 0.2s;
                }}
                .btn:hover {{ transform: scale(1.05); }}
                .btn-secondary {{
                    background: #576b95;
                }}
                .loading {{
                    width: 40px;
                    height: 40px;
                    border: 4px solid #f3f3f3;
                    border-top: 4px solid #07c160;
                    border-radius: 50%;
                    animation: spin 1s linear infinite;
                    margin: 20px auto;
                }}
                @keyframes spin {{
                    0% {{ transform: rotate(0deg); }}
                    100% {{ transform: rotate(360deg); }}
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="loading"></div>
                <h2>正在跳转到小程序</h2>
                <p>如果没有自动跳转，请点击下方按钮</p>
                <a href="{scheme_link}" class="btn">打开小程序</a>
                {"<br><a href='" + url_link + "' class='btn btn-secondary'>备用链接</a>" if url_link else ""}
            </div>
            <script>
                // 自动跳转
                setTimeout(function() {{
                    window.location.href = "{scheme_link}";
                }}, 500);
            </script>
        </body>
        </html>
        """
        return HTMLResponse(html)
        
    except ValueError as e:
        return HTMLResponse(f"""
        <!DOCTYPE html>
        <html>
        <head><meta charset="utf-8"><title>错误</title></head>
        <body style="text-align:center;padding:50px;">
            <h2>参数错误</h2>
            <p>{str(e)}</p>
        </body>
        </html>
        """, status_code=400)
    except Exception as e:
        return HTMLResponse(f"""
        <!DOCTYPE html>
        <html>
        <head><meta charset="utf-8"><title>错误</title></head>
        <body style="text-align:center;padding:50px;">
            <h2>服务器错误</h2>
            <p>{str(e)}</p>
        </body>
        </html>
        """, status_code=500)


@app.get("/")
async def root():
    """首页 - 返回静态页面"""
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {
        "name": "微信小程序跳转API",
        "version": "1.0.0",
        "endpoints": {
            "POST /api/scheme": "生成 URL Scheme",
            "POST /api/urllink": "生成 URL Link (H5)",
            "POST /api/permanent": "生成永久链接",
            "GET /s/{sid}": "永久链接跳转页面",
            "GET /jump": "跳转页面"
        }
    }


@app.post("/api/permanent", response_model=PermanentLinkResponse)
async def create_permanent_link(req: PermanentLinkRequest):
    """
    生成永久链接
    
    将小程序参数存入数据库，返回永久有效的短链接
    访问时动态生成微信链接
    """
    try:
        sid = link_db.create_link(
            appid=req.appid,
            path=req.path,
            query=req.query,
            env_version=req.env_version,
            title=req.title
        )
        # 获取当前请求的 host
        return PermanentLinkResponse(
            success=True,
            sid=sid,
            link=f"/s/{sid}"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/s/{sid}", response_class=HTMLResponse)
async def permanent_link_page(sid: str):
    """
    永久链接跳转页面
    
    类似 http://mx.qrurl.net/h5/wxa/link?sid=xxx 的效果
    - PC微信：显示小程序码
    - 手机微信：显示"打开小程序"按钮
    """
    # 获取链接信息
    link_info = link_db.get_link(sid)
    if not link_info:
        return HTMLResponse("""
        <!DOCTYPE html>
        <html>
        <head><meta charset="utf-8"><title>链接不存在</title></head>
        <body style="text-align:center;padding:50px;">
            <h2>链接不存在或已失效</h2>
        </body>
        </html>
        """, status_code=404)
    
    # 增加访问次数
    link_db.increment_view(sid)
    
    appid = link_info["appid"]
    path = link_info["path"]
    query = link_info["query"]
    env_version = link_info["env_version"]
    title = link_info.get("title") or "小程序"
    view_count = link_info.get("view_count", 0)
    
    # 生成 URL Scheme (用于手机端跳转)
    scheme_link = ""
    try:
        result = wechat_service.generate_url_scheme(
            app_id=appid,
            path=path,
            query=query,
            env_version=env_version,
            expire_interval=1
        )
        if result["success"]:
            scheme_link = result["link"]
    except:
        pass
    
    # 返回类似图片效果的页面
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
        <title>{title} - 小程序</title>
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', sans-serif;
                background: #EDEDED;
                min-height: 100vh;
                display: flex;
                flex-direction: column;
            }}
            .header {{
                background: #4A4A4A;
                padding: 10px 15px;
                display: flex;
                align-items: center;
                justify-content: space-between;
            }}
            .header .close {{ color: white; font-size: 24px; cursor: pointer; }}
            .header .more {{ color: white; font-size: 20px; }}
            .container {{
                flex: 1;
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                padding: 40px 20px;
            }}
            .app-icon {{
                width: 80px;
                height: 80px;
                border-radius: 16px;
                background: linear-gradient(135deg, #FF6B6B, #FFE66D, #4ECDC4, #45B7D1);
                display: flex;
                align-items: center;
                justify-content: center;
                margin-bottom: 15px;
                box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            }}
            .app-icon svg {{
                width: 50px;
                height: 50px;
                fill: white;
            }}
            .app-name {{
                font-size: 18px;
                color: #333;
                margin-bottom: 8px;
            }}
            .app-type {{
                font-size: 14px;
                color: #999;
                display: flex;
                align-items: center;
                gap: 5px;
            }}
            .app-type svg {{
                width: 14px;
                height: 14px;
                fill: #999;
            }}
            
            /* 手机端：显示按钮 */
            .mobile-btn {{
                display: none;
                margin-top: 50px;
                padding: 15px 80px;
                background: #07C160;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 17px;
                cursor: pointer;
                text-decoration: none;
            }}
            .mobile-btn:active {{
                background: #06AD56;
            }}
            
            /* PC端：显示二维码 */
            .qrcode-box {{
                display: none;
                margin-top: 40px;
                text-align: center;
            }}
            .qrcode-box img {{
                width: 200px;
                height: 200px;
            }}
            .qrcode-box canvas {{
                width: 200px !important;
                height: 200px !important;
            }}
            .qrcode-tip {{
                margin-top: 10px;
                font-size: 14px;
                color: #576B95;
            }}
            
            .footer {{
                text-align: center;
                padding: 20px;
                color: #999;
                font-size: 12px;
            }}
            .footer a {{
                color: #576B95;
                text-decoration: none;
            }}
            .view-count {{
                color: #07C160;
            }}
            
            /* 响应式：手机显示按钮，PC显示二维码 */
            @media (max-width: 768px) {{
                .mobile-btn {{ display: inline-block; }}
                .qrcode-box {{ display: none !important; }}
            }}
            @media (min-width: 769px) {{
                .mobile-btn {{ display: none !important; }}
                .qrcode-box {{ display: block; }}
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="app-icon">
                <svg viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z"/></svg>
            </div>
            <div class="app-name">{title}</div>
            <div class="app-type">
                <svg viewBox="0 0 24 24"><path d="M3.9 12c0-1.71 1.39-3.1 3.1-3.1h4V7H7c-2.76 0-5 2.24-5 5s2.24 5 5 5h4v-1.9H7c-1.71 0-3.1-1.39-3.1-3.1zM8 13h8v-2H8v2zm9-6h-4v1.9h4c1.71 0 3.1 1.39 3.1 3.1s-1.39 3.1-3.1 3.1h-4V17h4c2.76 0 5-2.24 5-5s-2.24-5-5-5z"/></svg>
                小程序
            </div>
            
            <!-- 手机端按钮 -->
            <a href="{scheme_link}" class="mobile-btn" id="openBtn">打开小程序</a>
            
            <!-- PC端二维码 -->
            <div class="qrcode-box">
                <div id="qrcode"></div>
                <div class="qrcode-tip">微信扫码打开小程序</div>
            </div>
        </div>
        
        <div class="footer">
            该内容由用户自行制作，被查看了 <span class="view-count">{view_count}</span> 次
            <br><br>
            <a href="javascript:void(0)">投诉</a>
        </div>
        
        <!-- 二维码生成库 -->
        <script src="https://cdn.bootcdn.net/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"></script>
        <script>
            // 生成二维码（当前页面URL）
            var qrcodeUrl = window.location.href;
            if (document.getElementById('qrcode')) {{
                new QRCode(document.getElementById('qrcode'), {{
                    text: qrcodeUrl,
                    width: 200,
                    height: 200,
                    colorDark: '#000000',
                    colorLight: '#ffffff',
                    correctLevel: QRCode.CorrectLevel.M
                }});
            }}
            
            // 检测是否在微信中打开
            var isWeChat = /MicroMessenger/i.test(navigator.userAgent);
            var isMobile = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
            
            // 如果在微信手机端，尝试自动跳转
            if (isWeChat && isMobile && "{scheme_link}") {{
                // 延迟一下再跳转，让页面先显示
                setTimeout(function() {{
                    window.location.href = "{scheme_link}";
                }}, 100);
            }}
        </script>
    </body>
    </html>
    """
    return HTMLResponse(html)


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    
    # SSL 证书配置
    ssl_keyfile = os.getenv("SSL_KEYFILE")  # 私钥文件路径
    ssl_certfile = os.getenv("SSL_CERTFILE")  # 证书文件路径
    
    if ssl_keyfile and ssl_certfile:
        # HTTPS 模式
        uvicorn.run(app, host=host, port=port, 
                   ssl_keyfile=ssl_keyfile, ssl_certfile=ssl_certfile)
    else:
        # HTTP 模式
        uvicorn.run(app, host=host, port=port)
