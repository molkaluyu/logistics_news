"""Tests for src/extractor.py — parse_json_from_llm and mocked LLM extraction."""

import json
from unittest.mock import patch

import pytest

from src.extractor import extract_article, extract_news_links, parse_json_from_llm


# ---------------------------------------------------------------------------
# parse_json_from_llm tests
# ---------------------------------------------------------------------------


class TestParseJsonFromLlm:
    """Test the JSON extraction helper with various LLM output formats."""

    def test_valid_json_array(self):
        """直接解析有效 JSON 数组。"""
        raw = '[{"title": "a", "url": "http://example.com"}]'
        result = parse_json_from_llm(raw)
        assert isinstance(result, list)
        assert result[0]["title"] == "a"

    def test_valid_json_object(self):
        """直接解析有效 JSON 对象。"""
        raw = '{"title": "hello", "content": "world"}'
        result = parse_json_from_llm(raw)
        assert isinstance(result, dict)
        assert result["title"] == "hello"

    def test_extract_json_code_block(self):
        """提取 ```json 代码块中的 JSON。"""
        raw = (
            "以下是提取结果：\n"
            "```json\n"
            '[{"title": "news1", "url": "/news/1"}]\n'
            "```\n"
            "希望对你有帮助。"
        )
        result = parse_json_from_llm(raw)
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["title"] == "news1"

    def test_extract_code_block_without_json_tag(self):
        """提取不带 json 标记的代码块。"""
        raw = "结果如下：\n```\n{\"title\": \"test\"}\n```"
        result = parse_json_from_llm(raw)
        assert isinstance(result, dict)
        assert result["title"] == "test"

    def test_extract_json_with_surrounding_text(self):
        """提取含有前后文字的 JSON。"""
        raw = '根据网页内容，提取到以下新闻：[{"title": "a", "url": "b"}] 以上就是全部结果。'
        result = parse_json_from_llm(raw)
        assert isinstance(result, list)
        assert result[0]["url"] == "b"

    def test_extract_object_with_surrounding_text(self):
        """提取含有前后文字的 JSON 对象。"""
        raw = '提取结果为：{"title": "test", "content": "body"} 完毕。'
        result = parse_json_from_llm(raw)
        assert isinstance(result, dict)
        assert result["content"] == "body"

    def test_invalid_input_raises_value_error(self):
        """无效输入抛出 ValueError。"""
        with pytest.raises(ValueError):
            parse_json_from_llm("这里没有任何 JSON 内容")

    def test_empty_string_raises_value_error(self):
        """空字符串抛出 ValueError。"""
        with pytest.raises(ValueError):
            parse_json_from_llm("")

    def test_none_raises_value_error(self):
        """None 输入抛出 ValueError。"""
        with pytest.raises(ValueError):
            parse_json_from_llm(None)


# ---------------------------------------------------------------------------
# extract_news_links tests (mocked)
# ---------------------------------------------------------------------------


class TestExtractNewsLinks:
    """Test extract_news_links with mocked call_doubao."""

    @patch("src.extractor.call_doubao")
    def test_basic_extraction(self, mock_call):
        """基本新闻链接提取。"""
        mock_call.return_value = json.dumps([
            {"title": "新闻一", "url": "/news/1"},
            {"title": "新闻二", "url": "https://example.com/news/2"},
        ])

        html = "<html><body><a href='/news/1'>新闻一</a></body></html>"
        result = extract_news_links(html, "https://example.com")

        assert len(result) == 2
        # 相对 URL 应被补全
        assert result[0]["url"] == "https://example.com/news/1"
        # 绝对 URL 保持不变
        assert result[1]["url"] == "https://example.com/news/2"

    @patch("src.extractor.call_doubao")
    def test_empty_result(self, mock_call):
        """LLM 返回空数组。"""
        mock_call.return_value = "[]"
        result = extract_news_links("<html></html>", "https://example.com")
        assert result == []

    @patch("src.extractor.call_doubao")
    def test_respects_max_articles(self, mock_call):
        """结果数量受 MAX_ARTICLES_PER_SITE 限制。"""
        items = [{"title": f"news{i}", "url": f"/n/{i}"} for i in range(50)]
        mock_call.return_value = json.dumps(items)

        result = extract_news_links("<html></html>", "https://example.com")
        # 默认 MAX_ARTICLES_PER_SITE = 20
        assert len(result) <= 20

    @patch("src.extractor.call_doubao")
    def test_skips_malformed_items(self, mock_call):
        """跳过格式不正确的条目。"""
        mock_call.return_value = json.dumps([
            {"title": "ok", "url": "/good"},
            {"bad": "item"},
            {"title": "also ok", "url": "/fine"},
        ])

        result = extract_news_links("<html></html>", "https://example.com")
        assert len(result) == 2


# ---------------------------------------------------------------------------
# extract_article tests (mocked)
# ---------------------------------------------------------------------------


class TestExtractArticle:
    """Test extract_article with mocked call_doubao."""

    @patch("src.extractor.call_doubao")
    def test_basic_article_extraction(self, mock_call):
        """基本文章提取。"""
        mock_call.return_value = json.dumps({
            "title": "航运动态",
            "publish_date": "2025-01-15",
            "content": "今日航运市场消息...",
        })

        html = "<html><body><h1>航运动态</h1><p>今日航运市场消息...</p></body></html>"
        result = extract_article(html)

        assert result["title"] == "航运动态"
        assert result["publish_date"] == "2025-01-15"
        assert "航运" in result["content"]

    @patch("src.extractor.call_doubao")
    def test_article_with_code_block_response(self, mock_call):
        """LLM 返回带代码块的 JSON。"""
        mock_call.return_value = (
            "```json\n"
            '{"title": "test", "publish_date": "", "content": "body"}\n'
            "```"
        )

        result = extract_article("<html><body>test</body></html>")
        assert result["title"] == "test"
        assert result["content"] == "body"

    @patch("src.extractor.call_doubao")
    def test_non_dict_response_returns_empty(self, mock_call):
        """LLM 返回非 dict 时返回空结构。"""
        mock_call.return_value = "[]"
        result = extract_article("<html></html>")
        assert result == {"title": "", "publish_date": "", "content": ""}
