"""测试用新闻上传 API，接口格式与生产环境一致。使用 SQLite 存储。"""

import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="物流新闻测试服务器")

DB_PATH = Path(__file__).parent / "news_test.db"
AUTH_TOKEN = "news_639123416323x"


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS news (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT,
                info_type TEXT,
                freight_type TEXT,
                content TEXT,
                content_hash TEXT UNIQUE,
                link_url TEXT,
                pub_date TEXT,
                mode TEXT,
                geo_location TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


@contextmanager
def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _hash(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()


class UploadPayload(BaseModel):
    geo_location: str | None = None
    info_type: str | None = "新闻"
    freight_type: str | None = None
    content_list: list[str] | None = None
    read_image: bool = False
    mode: str | None = "news"
    source: str | None = None
    link_url: str | None = None
    pub_date: str | None = None
    # 查重字段
    signal_content: str | None = None
    need_hash: bool = False
    # PDF 字段
    pdf_link: str | None = None
    start_index: int | None = None
    keep_last: bool | None = None


def _verify_token(authorization: str | None):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid token")
    token = authorization.split(" ", 1)[1]
    if token != AUTH_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid token")


@app.on_event("startup")
def startup():
    init_db()


@app.post("/news/upload/text")
def upload_text(payload: UploadPayload, authorization: str = Header(None)):
    _verify_token(authorization)

    # 查重请求
    if payload.signal_content is not None:
        content_hash = _hash(payload.signal_content)
        with get_db() as conn:
            row = conn.execute(
                "SELECT 1 FROM news WHERE content_hash = ?", (content_hash,)
            ).fetchone()
        return {"is_existed": row is not None}

    # 新闻上传请求
    if payload.content_list:
        inserted = 0
        skipped = 0
        with get_db() as conn:
            for content in payload.content_list:
                content_hash = _hash(content)
                try:
                    conn.execute(
                        """INSERT INTO news
                           (source, info_type, freight_type, content, content_hash,
                            link_url, pub_date, mode, geo_location)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            payload.source,
                            payload.info_type,
                            payload.freight_type,
                            content,
                            content_hash,
                            payload.link_url,
                            payload.pub_date,
                            payload.mode,
                            payload.geo_location,
                        ),
                    )
                    inserted += 1
                except sqlite3.IntegrityError:
                    skipped += 1
        return {
            "success": True,
            "inserted": inserted,
            "skipped_duplicates": skipped,
        }

    return {"success": True, "message": "no content to process"}


@app.get("/news/list")
def list_news(source: str = None, limit: int = 50):
    """查看已存储的新闻（方便调试）"""
    with get_db() as conn:
        if source:
            rows = conn.execute(
                "SELECT * FROM news WHERE source = ? ORDER BY id DESC LIMIT ?",
                (source, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM news ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
    return {"count": len(rows), "news": [dict(r) for r in rows]}


@app.get("/news/stats")
def stats():
    """统计信息"""
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM news").fetchone()[0]
        sources = conn.execute(
            "SELECT source, COUNT(*) as cnt FROM news GROUP BY source ORDER BY cnt DESC"
        ).fetchall()
    return {
        "total": total,
        "by_source": [{"source": r[0], "count": r[1]} for r in sources],
    }
