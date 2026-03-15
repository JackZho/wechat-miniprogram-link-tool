"""
微信小程序 API 封装
"""
import requests
import time
from typing import Optional, Dict, Any


class WeChatMiniProgramAPI:
    """微信小程序 API 类"""
    
    BASE_URL = "https://api.weixin.qq.com"
    
    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self._access_token: Optional[str] = None
        self._token_expires_at: float = 0
    
    def get_access_token(self) -> str:
        """获取 access_token"""
        if self._access_token and time.time() < self._token_expires_at:
            return self._access_token
        
        url = f"{self.BASE_URL}/cgi-bin/token"
        params = {
            "grant_type": "client_credential",
            "appid": self.app_id,
            "secret": self.app_secret
        }
        
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if "access_token" in data:
            self._access_token = data["access_token"]
            self._token_expires_at = time.time() + data.get("expires_in", 7200) - 300
            return self._access_token
        else:
            raise Exception(f"获取 access_token 失败: {data.get('errmsg', '未知错误')}")
    
    def generate_url_scheme(self, path: str = "", query: str = "", 
                           env_version: str = "release",
                           expire_type: int = 0,
                           expire_time: int = 0,
                           expire_interval: int = 30) -> Dict[str, Any]:
        """
        生成 URL Scheme
        
        Args:
            path: 小程序页面路径
            query: 页面参数
            env_version: 版本类型 release/trial/develop
            expire_type: 0=永久有效 1=到期时间 2=间隔天数
            expire_time: 到期时间戳(expire_type=1时有效)
            expire_interval: 间隔天数(expire_type=2时有效)
        """
        access_token = self.get_access_token()
        url = f"{self.BASE_URL}/wxa/generatescheme?access_token={access_token}"
        
        data = {
            "jump_wxa": {
                "path": path,
                "query": query,
                "env_version": env_version
            },
            "expire_type": expire_type
        }
        
        if expire_type == 1:
            data["expire_time"] = expire_time
        elif expire_type == 2:
            data["expire_interval"] = expire_interval
        
        response = requests.post(url, json=data, timeout=10)
        result = response.json()
        
        if result.get("errcode", 0) == 0:
            return {"success": True, "openlink": result.get("openlink", "")}
        else:
            return {"success": False, "error": result.get("errmsg", "未知错误")}

    def generate_url_link(self, path: str = "", query: str = "",
                         env_version: str = "release",
                         expire_type: int = 0,
                         expire_time: int = 0,
                         expire_interval: int = 30,
                         cloud_base: Optional[Dict] = None) -> Dict[str, Any]:
        """
        生成 URL Link (H5链接)
        
        Args:
            path: 小程序页面路径
            query: 页面参数
            env_version: 版本类型
            expire_type: 过期类型
            expire_time: 过期时间戳
            expire_interval: 过期天数
            cloud_base: 云开发配置
        """
        access_token = self.get_access_token()
        url = f"{self.BASE_URL}/wxa/generate_urllink?access_token={access_token}"
        
        data = {
            "path": path,
            "query": query,
            "env_version": env_version,
            "expire_type": expire_type
        }
        
        if expire_type == 1:
            data["expire_time"] = expire_time
        elif expire_type == 2:
            data["expire_interval"] = expire_interval
        
        if cloud_base:
            data["cloud_base"] = cloud_base
        
        response = requests.post(url, json=data, timeout=10)
        result = response.json()
        
        if result.get("errcode", 0) == 0:
            return {"success": True, "url_link": result.get("url_link", "")}
        else:
            return {"success": False, "error": result.get("errmsg", "未知错误")}
    
    def generate_qrcode(self, path: str, width: int = 430,
                       auto_color: bool = False,
                       line_color: Optional[Dict] = None,
                       is_hyaline: bool = False,
                       env_version: str = "release") -> Dict[str, Any]:
        """
        生成小程序码
        
        Args:
            path: 小程序页面路径(需要带参数)
            width: 二维码宽度
            auto_color: 自动配置线条颜色
            line_color: 线条颜色 {"r":0,"g":0,"b":0}
            is_hyaline: 是否透明底色
            env_version: 版本类型
        """
        access_token = self.get_access_token()
        url = f"{self.BASE_URL}/wxa/getwxacodeunlimit?access_token={access_token}"
        
        # 分离 path 和 scene
        if "?" in path:
            page, scene = path.split("?", 1)
        else:
            page = path
            scene = ""
        
        data = {
            "page": page if page else None,
            "scene": scene if scene else "default",
            "width": width,
            "auto_color": auto_color,
            "is_hyaline": is_hyaline,
            "env_version": env_version
        }
        
        if line_color:
            data["line_color"] = line_color
        
        response = requests.post(url, json=data, timeout=30)
        
        # 检查是否返回图片
        content_type = response.headers.get("Content-Type", "")
        if "image" in content_type:
            return {"success": True, "image_data": response.content}
        else:
            result = response.json()
            return {"success": False, "error": result.get("errmsg", "未知错误")}
    
    def generate_simple_qrcode(self, path: str, width: int = 430) -> Dict[str, Any]:
        """
        生成普通小程序二维码 (有数量限制但路径可带参数)
        """
        access_token = self.get_access_token()
        url = f"{self.BASE_URL}/cgi-bin/wxaapp/createwxaqrcode?access_token={access_token}"
        
        data = {
            "path": path,
            "width": width
        }
        
        response = requests.post(url, json=data, timeout=30)
        
        content_type = response.headers.get("Content-Type", "")
        if "image" in content_type:
            return {"success": True, "image_data": response.content}
        else:
            result = response.json()
            return {"success": False, "error": result.get("errmsg", "未知错误")}
