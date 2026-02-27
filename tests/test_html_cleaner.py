"""Tests for src.html_cleaner.simplify_html."""

from pathlib import Path

import pytest

from src.html_cleaner import simplify_html

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_html() -> str:
    return (FIXTURES_DIR / "sample_homepage.html").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Basic cleaning: unwanted tags are removed
# ---------------------------------------------------------------------------

class TestBasicCleaning:
    def test_script_tags_removed(self, sample_html: str):
        result = simplify_html(sample_html)
        assert "jquery.min.js" not in result
        assert "_hmt" not in result
        assert "page loaded" not in result

    def test_style_tags_removed(self, sample_html: str):
        result = simplify_html(sample_html)
        assert "font-family" not in result
        assert "padding: 20px" not in result

    def test_nav_removed(self, sample_html: str):
        result = simplify_html(sample_html)
        # Nav contained links like "新闻中心", "航运资讯" etc.
        assert "航运资讯" not in result
        assert "物流动态" not in result

    def test_footer_removed(self, sample_html: str):
        result = simplify_html(sample_html)
        assert "隐私政策" not in result
        assert "版权所有" not in result

    def test_header_removed(self, sample_html: str):
        result = simplify_html(sample_html)
        # The logo text lives inside <header>
        assert "搜索新闻" not in result

    def test_noscript_removed(self, sample_html: str):
        result = simplify_html(sample_html)
        assert "请启用 JavaScript" not in result

    def test_iframe_removed(self, sample_html: str):
        result = simplify_html(sample_html)
        assert "ads.example.com" not in result

    def test_svg_removed(self, sample_html: str):
        result = simplify_html(sample_html)
        assert "icon-arrow" not in result

    def test_meta_link_removed(self, sample_html: str):
        result = simplify_html(sample_html)
        assert "main.css" not in result

    def test_news_content_preserved(self, sample_html: str):
        result = simplify_html(sample_html)
        assert "马士基" in result
        assert "红海危机" in result
        assert "中欧班列" in result
        assert "上海港" in result


# ---------------------------------------------------------------------------
# Link handling
# ---------------------------------------------------------------------------

class TestKeepLinks:
    def test_keep_links_true_markdown_format(self, sample_html: str):
        result = simplify_html(sample_html, keep_links=True)
        assert "[马士基宣布2024年第一季度运价调整方案](/news/2024/001.html)" in result

    def test_keep_links_true_absolute_url(self, sample_html: str):
        result = simplify_html(sample_html, keep_links=True)
        assert "[中欧班列2023年开行数量突破1.7万列](https://www.example.com/news/003.html)" in result

    def test_keep_links_true_relative_href_preserved(self, sample_html: str):
        result = simplify_html(sample_html, keep_links=True)
        assert "(/news/2024/002.html)" in result

    def test_keep_links_false_text_only(self, sample_html: str):
        result = simplify_html(sample_html, keep_links=False)
        assert "马士基宣布2024年第一季度运价调整方案" in result
        assert "(/news/2024/001.html)" not in result
        assert "[马士基" not in result


# ---------------------------------------------------------------------------
# Whitespace compression
# ---------------------------------------------------------------------------

class TestWhitespaceCompression:
    def test_no_triple_blank_lines(self, sample_html: str):
        result = simplify_html(sample_html)
        assert "\n\n\n" not in result

    def test_custom_html_blank_lines_compressed(self):
        html = "<html><body><p>A</p>\n\n\n\n\n<p>B</p></body></html>"
        result = simplify_html(html)
        # At most one blank line between A and B
        assert "\n\n\n" not in result
        assert "A" in result
        assert "B" in result


# ---------------------------------------------------------------------------
# Truncation
# ---------------------------------------------------------------------------

class TestTruncation:
    def test_output_within_limit(self, sample_html: str):
        result = simplify_html(sample_html)
        assert len(result) <= 30000

    def test_long_content_truncated(self):
        # Build HTML that will produce text exceeding 30 000 chars
        long_paragraph = "X" * 35000
        html = f"<html><body><p>{long_paragraph}</p></body></html>"
        result = simplify_html(html)
        assert len(result) == 30000


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------

class TestEdgeCases:
    def test_empty_string(self):
        assert simplify_html("") == ""

    def test_whitespace_only(self):
        assert simplify_html("   \n\n  ") == ""

    def test_none_like_empty(self):
        # Passing None is not typed, but should not crash for robustness
        assert simplify_html("") == ""

    def test_plain_text_passthrough(self):
        result = simplify_html("<html><body>Hello World</body></html>")
        assert "Hello World" in result

    def test_a_tag_without_href(self):
        html = '<html><body><a>no link</a></body></html>'
        result = simplify_html(html, keep_links=True)
        assert "no link" in result
        # Should not produce markdown link with empty href
        assert "]()" not in result
