"""
微信小程序 API 服务
"""
import time
import requests
from typing import Optional, Dict, Any
from threading import Lock


class WeChatTokenManager:
    """微信 Token 管理器 - 支持多个小程序"""
    
    BASE_URL = "https://api.weixin.qq.com"
    
    def __init__(self):
        self._tokens: Dict[str, Dict] = {}  # {app_id: {token, expires_at, secret}}
        self._lock = Lock()
    
    def register_app(self, app_id: str, app_secret: str):
        """注册小程序"""
        with self._lock:
            self._tokens[app_id] = {
                "token": None,
                "expires_at": 0,
                "secret": app_secret
            }
    
    def get_token(self, app_id: str) -> str:
        """获取 access_token"""
        with self._lock:
            if app_id not in self._tokens:
                raise ValueError(f"未注册的 AppID: {app_id}")
            
            app_data = self._tokens[app_id]
            
            # 检查缓存
            if app_data["token"] and time.time() < app_data["expires_at"]:
                return app_data["token"]
            
            # 重新获取
            url = f"{self.BASE_URL}/cgi-bin/token"
            params = {
                "grant_type": "client_credential",
                "appid": app_id,
                "secret": app_data["secret"]
            }
            
            resp = requests.get(url, params=params, timeout=10)
            data = resp.json()
            
            if "access_token" in data:
                app_data["token"] = data["access_token"]
                app_data["expires_at"] = time.time() + data.get("expires_in", 7200) - 300
                return app_data["token"]
            else:
                raise Exception(f"获取token失败: {data.get('errmsg', '未知错误')}")


class WeChatMiniProgramService:
    """微信小程序服务"""
    
    BASE_URL = "https://api.weixin.qq.com"
    
    def __init__(self, token_manager: WeChatTokenManager):
        self.token_manager = token_manager
    
    def generate_url_scheme(self, app_id: str, path: str = "", 
                           query: str = "", env_version: str = "release",
                           expire_interval: int = 30) -> Dict[str, Any]:
        """生成 URL Scheme"""
        token = self.token_manager.get_token(app_id)
        url = f"{self.BASE_URL}/wxa/generatescheme?access_token={token}"
        
        data = {
            "jump_wxa": {
                "path": path,
                "query": query,
                "env_version": env_version
            },
            "expire_type": 2,
            "expire_interval": expire_interval
        }
        
        resp = requests.post(url, json=data, timeout=10)
        result = resp.json()
        
        if result.get("errcode", 0) == 0:
            return {"success": True, "link": result.get("openlink", "")}
        return {"success": False, "error": result.get("errmsg", "未知错误")}
    
    def generate_url_link(self, app_id: str, path: str = "",
                         query: str = "", env_version: str = "release",
                         expire_interval: int = 30) -> Dict[str, Any]:
        """生成 URL Link (H5)"""
        token = self.token_manager.get_token(app_id)
        url = f"{self.BASE_URL}/wxa/generate_urllink?access_token={token}"
        
        data = {
            "path": path,
            "query": query,
            "env_version": env_version,
            "expire_type": 2,
            "expire_interval": expire_interval
        }
        
        resp = requests.post(url, json=data, timeout=10)
        result = resp.json()
        
        if result.get("errcode", 0) == 0:
            return {"success": True, "link": result.get("url_link", "")}
        return {"success": False, "error": result.get("errmsg", "未知错误")}
