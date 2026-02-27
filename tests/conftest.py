import pytest
from pathlib import Path


@pytest.fixture
def fixtures_dir():
    """返回 tests/fixtures 目录路径"""
    return Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_html(fixtures_dir):
    """读取示例首页 HTML"""
    html_path = fixtures_dir / "sample_homepage.html"
    return html_path.read_text(encoding="utf-8")
