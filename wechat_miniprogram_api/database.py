"""
简单的 SQLite 数据库存储
用于实现永久链接
"""
import sqlite3
import os
import hashlib
import time
from typing import Optional, Dict
from threading import Lock


class LinkDatabase:
    """链接数据库"""
    
    def __init__(self, db_path: str = "links.db"):
        self.db_path = db_path
        self._lock = Lock()
        self._init_db()
    
    def _init_db(self):
        """初始化数据库"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS links (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sid TEXT UNIQUE NOT NULL,
                    appid TEXT NOT NULL,
                    path TEXT DEFAULT '',
                    query TEXT DEFAULT '',
                    env_version TEXT DEFAULT 'release',
                    title TEXT DEFAULT '',
                    created_at INTEGER NOT NULL,
                    view_count INTEGER DEFAULT 0
                )
            """)
            conn.commit()
    
    def generate_sid(self, appid: str, path: str, query: str) -> str:
        """生成短链接ID"""
        data = f"{appid}:{path}:{query}:{time.time()}"
        hash_str = hashlib.md5(data.encode()).hexdigest()[:8]
        return hash_str.upper()
    
    def create_link(self, appid: str, path: str = "", query: str = "",
                   env_version: str = "release", title: str = "") -> str:
        """创建永久链接，返回 sid"""
        sid = self.generate_sid(appid, path, query)
        
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                try:
                    conn.execute("""
                        INSERT INTO links (sid, appid, path, query, env_version, title, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (sid, appid, path, query, env_version, title, int(time.time())))
                    conn.commit()
                except sqlite3.IntegrityError:
                    # sid 冲突，重新生成
                    sid = self.generate_sid(appid, path, query + str(time.time()))
                    conn.execute("""
                        INSERT INTO links (sid, appid, path, query, env_version, title, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (sid, appid, path, query, env_version, title, int(time.time())))
                    conn.commit()
        
        return sid
    
    def get_link(self, sid: str) -> Optional[Dict]:
        """获取链接信息"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM links WHERE sid = ?", (sid,)
            )
            row = cursor.fetchone()
            if row:
                return dict(row)
        return None
    
    def increment_view(self, sid: str):
        """增加访问次数"""
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "UPDATE links SET view_count = view_count + 1 WHERE sid = ?",
                    (sid,)
                )
                conn.commit()
