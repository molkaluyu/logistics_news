"""LLM extraction module using Doubao (Volcengine ARK) via OpenAI-compatible client."""

import json
import logging
import re
from urllib.parse import urljoin

from openai import OpenAI

from config.settings import get_settings
from src.html_cleaner import simplify_html

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "你是一个物流新闻数据提取助手。你的任务是从提供的网页内容中提取结构化信息。"
    "请严格按照要求的 JSON 格式返回结果，不要包含任何额外的解释文字。"
)


def _get_client() -> OpenAI:
    """创建 OpenAI 兼容客户端。"""
    s = get_settings()
    return OpenAI(api_key=s.DOUBAO_API_KEY, base_url=s.DOUBAO_BASE_URL)


def call_doubao(prompt: str, system_prompt: str = "") -> str:
    """调用豆包大模型，返回文本响应。

    带 retry 逻辑（RETRY_TIMES 次）。temperature=0.1。
    """
    s = get_settings()
    client = _get_client()

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    last_exc: Exception | None = None
    for attempt in range(1, s.RETRY_TIMES + 1):
        try:
            response = client.chat.completions.create(
                model=s.DOUBAO_MODEL,
                messages=messages,
                temperature=0.1,
            )
            return response.choices[0].message.content
        except Exception as exc:
            last_exc = exc
            logger.warning(
                "call_doubao attempt %d/%d failed: %s", attempt, s.RETRY_TIMES, exc
            )

    raise last_exc  # type: ignore[misc]


def parse_json_from_llm(text: str) -> list | dict:
    """从 LLM 响应中提取 JSON。

    容错处理：
    1. 先尝试直接 json.loads
    2. 尝试提取 ```json ... ``` 代码块
    3. 尝试用正则找第一个 [ 或 { 到最后一个 ] 或 }
    4. 全部失败则 raise ValueError
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("输入为空或非字符串")

    # 1. 直接解析
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 2. 提取 ```json ... ``` 代码块
    match = re.search(r"```(?:json)?\s*\n?(.*?)```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 3. 找第一个 [ 或 { 到最后一个 ] 或 }
    bracket_match = re.search(r"(\[.*\]|\{.*\})", text, re.DOTALL)
    if bracket_match:
        try:
            return json.loads(bracket_match.group(1))
        except json.JSONDecodeError:
            pass

    raise ValueError(f"Failed to parse JSON from LLM response: {text[:200]}")


def extract_news_links(html: str, site_url: str) -> list[dict]:
    """从首页 HTML 提取新闻链接列表。

    1. simplify_html 清理（保留链接）
    2. 构建 prompt 要求 LLM 返回 JSON 数组
    3. call_doubao + parse_json_from_llm
    4. 限制数量 MAX_ARTICLES_PER_SITE
    5. 处理相对 URL

    Returns:
        list[dict]，每个 dict 有 title 和 url 字段。
    """
    s = get_settings()
    cleaned = simplify_html(html, keep_links=True)

    prompt = (
        "以下是一个物流/货代/航运公司网站首页的内容。"
        "请从中提取所有新闻文章的标题和链接。\n\n"
        "要求：\n"
        "- 只提取新闻/资讯/动态类文章，忽略产品介绍、公司简介等非新闻内容\n"
        "- 返回 JSON 数组，每个元素格式为: {\"title\": \"新闻标题\", \"url\": \"链接地址\"}\n"
        "- 如果没有找到新闻链接，返回空数组 []\n\n"
        f"网页内容：\n{cleaned}"
    )

    response = call_doubao(prompt, system_prompt=SYSTEM_PROMPT)
    links = parse_json_from_llm(response)

    if not isinstance(links, list):
        logger.warning("extract_news_links: expected list, got %s", type(links))
        return []

    # 限制数量
    links = links[: s.MAX_ARTICLES_PER_SITE]

    # 处理相对 URL
    results = []
    for item in links:
        if not isinstance(item, dict) or "title" not in item or "url" not in item:
            continue
        url = item["url"]
        if url and not url.startswith(("http://", "https://")):
            url = urljoin(site_url, url)
        results.append({"title": item["title"], "url": url})

    return results


def extract_article(html: str) -> dict:
    """从文章页 HTML 提取结构化内容。

    1. simplify_html 清理（不保留链接）
    2. 构建 prompt 要求返回结构化 JSON
    3. call_doubao + parse_json_from_llm

    Returns:
        dict，包含 title、publish_date、content 字段。
    """
    cleaned = simplify_html(html, keep_links=False)

    prompt = (
        "以下是一篇物流/货代/航运行业的新闻文章网页内容。"
        "请提取文章的结构化信息。\n\n"
        "要求：\n"
        "- 返回 JSON 对象，格式为: "
        '{\"title\": \"文章标题\", \"publish_date\": \"发布日期\", \"content\": \"正文内容\"}\n'
        "- publish_date 格式尽量统一为 YYYY-MM-DD，如果无法确定则留空字符串\n"
        "- content 为纯文本正文，保留段落分隔\n\n"
        f"网页内容：\n{cleaned}"
    )

    response = call_doubao(prompt, system_prompt=SYSTEM_PROMPT)
    article = parse_json_from_llm(response)

    if not isinstance(article, dict):
        logger.warning("extract_article: expected dict, got %s", type(article))
        return {"title": "", "publish_date": "", "content": ""}

    return {
        "title": article.get("title", ""),
        "publish_date": article.get("publish_date", ""),
        "content": article.get("content", ""),
    }
