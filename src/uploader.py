"""上传模块，对接远程新闻上传 API。"""

import logging
import requests
from config.settings import get_settings

logger = logging.getLogger(__name__)


def check_is_existed(source: str, signal_content: str, freight_type: str = None) -> bool:
    """检查内容是否已存在。

    Args:
        source: 来源标识
        signal_content: 用于查重的内容
        freight_type: 货运类型（可选）

    Returns:
        True 表示已存在，False 表示不存在。请求失败时返回 False（允许上传）。
    """
    s = get_settings()
    if not s.UPLOAD_URL:
        return False

    payload = {
        "source": source,
        "freight_type": freight_type,
        "signal_content": signal_content,
        "need_hash": False,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {s.UPLOAD_TOKEN}",
    }

    try:
        resp = requests.post(s.UPLOAD_URL, json=payload, headers=headers, timeout=30)
        if resp.status_code == 200:
            is_existed = resp.json().get("is_existed", False)
            logger.debug(f"查重结果: {source} -> {is_existed}")
            return is_existed
        logger.warning(f"查重请求失败: {resp.status_code}")
        return False
    except Exception as e:
        logger.error(f"查重请求异常: {e}")
        return False


def send_data(
    content_list: list[str],
    source: str,
    link_url: str,
    pub_date: str,
    info_type: str = "新闻",
    mode: str = "news",
    geo_location: str = None,
    freight_type: str = None,
    read_image: bool = False,
) -> bool:
    """上传新闻数据到远程服务器。

    Args:
        content_list: 内容列表，每项格式为 "标题+内容"
        source: 来源标识
        link_url: 文章链接
        pub_date: 发布日期
        info_type: 信息类型，默认 "新闻"
        mode: 模式，默认 "news"
        geo_location: 地理位置（可选）
        freight_type: 货运类型（可选）
        read_image: 是否读取图片，默认 False

    Returns:
        True 表示成功，False 表示失败（不抛异常）。
    """
    s = get_settings()
    if not s.UPLOAD_URL:
        logger.info("UPLOAD_URL 未配置，跳过上传")
        return True

    payload = {
        "geo_location": geo_location,
        "info_type": info_type,
        "freight_type": freight_type,
        "content_list": content_list,
        "read_image": read_image,
        "mode": mode,
        "source": source,
        "link_url": link_url,
        "pub_date": pub_date,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {s.UPLOAD_TOKEN}",
    }

    try:
        resp = requests.post(s.UPLOAD_URL, json=payload, headers=headers, timeout=30)
        resp.raise_for_status()
        logger.info(f"上传成功: source={source}, {len(content_list)} 条内容")
        return True
    except Exception as e:
        logger.error(f"上传失败: {e}")
        return False
