import logging
import requests
from config.settings import get_settings

logger = logging.getLogger(__name__)


def send_wechat_notification(results: list[dict], total_time: float) -> bool:
    """发送企业微信通知
    - results: [{"site_name": "xxx", "article_count": N, "success": True/False}, ...]
    - total_time: 总耗时（秒）
    - WECHAT_WEBHOOK 为空则跳过，返回 True
    - 构建 markdown 格式消息：
      标题：物流新闻采集完成
      内容：各网站采集结果 + 总耗时
    - POST 到 webhook
    - 异常不抛出，log error 并返回 False
    """
    s = get_settings()
    if not s.WECHAT_WEBHOOK:
        logger.info("WECHAT_WEBHOOK 未配置，跳过通知")
        return True

    # 构建 markdown 消息
    total_articles = sum(r.get("article_count", 0) for r in results)
    success_count = sum(1 for r in results if r.get("success"))

    content_lines = [
        f"# 物流新闻采集完成",
        f"> 共采集 **{total_articles}** 篇文章，**{success_count}/{len(results)}** 个网站成功",
        f"> 总耗时：**{total_time:.1f}** 秒",
        "",
    ]
    for r in results:
        status = "✅" if r.get("success") else "❌"
        content_lines.append(f"- {status} {r['site_name']}：{r.get('article_count', 0)} 篇")

    payload = {
        "msgtype": "markdown",
        "markdown": {"content": "\n".join(content_lines)},
    }

    try:
        resp = requests.post(s.WECHAT_WEBHOOK, json=payload, timeout=10)
        resp.raise_for_status()
        logger.info("企业微信通知发送成功")
        return True
    except Exception as e:
        logger.error(f"企业微信通知发送失败: {e}")
        return False
