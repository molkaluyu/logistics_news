"""主采集流程编排模块。"""

import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from config import load_websites
from config.settings import get_settings
from src.browser import BrowserManager
from src.extractor import extract_news_links, extract_article
from src.uploader import send_data
from src.notifier import send_wechat_notification

logger = logging.getLogger(__name__)


@dataclass
class SiteResult:
    site_name: str
    site_url: str
    category: str = ""
    source: str = ""
    article_count: int = 0
    articles: list = field(default_factory=list)
    success: bool = True
    error: str = ""


class NewsCrawler:
    def __init__(self):
        self.settings = get_settings()

    def crawl_single_site(self, site: dict, browser: BrowserManager) -> SiteResult:
        """采集单个网站。

        1. 获取首页 HTML
        2. 提取新闻链接
        3. 逐篇提取文章内容
        4. 附加元数据
        5. 上传到远程服务器
        单篇失败不中断流程。
        """
        result = SiteResult(
            site_name=site["name"],
            site_url=site["url"],
            category=site.get("category", ""),
            source=site.get("source", ""),
        )
        try:
            logger.info(f"正在采集: {site['name']} ({site['url']})")
            homepage_html = browser.get_page_html(site["url"])

            news_links = extract_news_links(homepage_html, site["url"])
            logger.info(f"  发现 {len(news_links)} 条新闻链接")

            for link in news_links:
                try:
                    article_html = browser.get_page_html(link["url"])
                    article = extract_article(article_html)
                    article["source_site"] = site["name"]
                    article["source_url"] = link["url"]
                    article["crawl_time"] = datetime.now().isoformat()
                    result.articles.append(article)
                except Exception as e:
                    logger.warning(f"  文章提取失败 [{link.get('title', '')}]: {e}")

            result.article_count = len(result.articles)
            logger.info(f"  完成: {result.article_count} 篇文章")

            # 按网站上传
            if result.articles:
                self._upload_site_articles(result, site)

        except Exception as e:
            logger.error(f"网站采集失败 [{site['name']}]: {e}")
            result.success = False
            result.error = str(e)

        return result

    def _upload_site_articles(self, result: SiteResult, site: dict):
        """将单个网站的采集结果上传到远程服务器。"""
        content_list = []
        for article in result.articles:
            title = article.get("title", "")
            content = article.get("content", "")
            content_list.append(f"{title}{content}")

        pub_date = datetime.now().strftime("%Y-%m-%d")
        for article in result.articles:
            if article.get("publish_date"):
                pub_date = article["publish_date"]
                break

        send_data(
            content_list=content_list,
            source=site.get("source", result.site_name),
            link_url=site["url"],
            pub_date=pub_date,
            info_type="新闻",
            mode="news",
        )

    def run(self) -> list[SiteResult]:
        """运行完整采集流程。

        1. 加载网站列表
        2. 遍历采集（每站采集后立即上传）
        3. 发送企业微信通知
        4. 本地 JSON 备份
        """
        start_time = time.time()
        websites = load_websites()
        results = []
        all_articles = []

        logger.info(f"开始采集，共 {len(websites)} 个网站")

        with BrowserManager() as browser:
            for site in websites:
                result = self.crawl_single_site(site, browser)
                results.append(result)
                all_articles.extend(result.articles)

        total_time = time.time() - start_time

        # 通知
        notify_results = [
            {"site_name": r.site_name, "article_count": r.article_count, "success": r.success}
            for r in results
        ]
        send_wechat_notification(notify_results, total_time)

        # 本地备份
        self._save_local_backup(all_articles)

        logger.info(f"采集完成，共 {len(all_articles)} 篇文章，耗时 {total_time:.1f} 秒")
        return results

    def _save_local_backup(self, articles: list[dict]):
        """保存 JSON 备份到 logs/ 目录。"""
        if not articles:
            return
        logs_dir = Path("logs")
        logs_dir.mkdir(exist_ok=True)
        filename = f"articles_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = logs_dir / filename
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(articles, f, ensure_ascii=False, indent=2)
        logger.info(f"本地备份已保存: {filepath}")
