import pytest
from unittest.mock import patch, MagicMock
from src.notifier import send_wechat_notification


SAMPLE_RESULTS = [
    {"site_name": "马士基", "article_count": 5, "success": True},
    {"site_name": "中远海运", "article_count": 3, "success": True},
    {"site_name": "德迅物流", "article_count": 0, "success": False},
]


@patch("src.notifier.get_settings")
def test_skip_when_webhook_empty(mock_get_settings):
    """WECHAT_WEBHOOK 为空时跳过通知，返回 True"""
    settings = MagicMock()
    settings.WECHAT_WEBHOOK = ""
    mock_get_settings.return_value = settings

    result = send_wechat_notification(SAMPLE_RESULTS, 120.5)
    assert result is True


@patch("src.notifier.requests.post")
@patch("src.notifier.get_settings")
def test_send_success(mock_get_settings, mock_post):
    """通知发送成功返回 True"""
    settings = MagicMock()
    settings.WECHAT_WEBHOOK = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=test"
    mock_get_settings.return_value = settings

    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_post.return_value = mock_resp

    result = send_wechat_notification(SAMPLE_RESULTS, 120.5)
    assert result is True
    mock_post.assert_called_once()

    # 验证 payload 格式
    call_kwargs = mock_post.call_args
    payload = call_kwargs.kwargs.get("json") or call_kwargs[1].get("json")
    assert payload["msgtype"] == "markdown"
    content = payload["markdown"]["content"]
    assert "物流新闻采集完成" in content


@patch("src.notifier.requests.post")
@patch("src.notifier.get_settings")
def test_send_failure_no_exception(mock_get_settings, mock_post):
    """请求异常时不抛出异常，返回 False"""
    settings = MagicMock()
    settings.WECHAT_WEBHOOK = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=test"
    mock_get_settings.return_value = settings

    mock_post.side_effect = Exception("network error")

    result = send_wechat_notification(SAMPLE_RESULTS, 120.5)
    assert result is False


@patch("src.notifier.requests.post")
@patch("src.notifier.get_settings")
def test_message_contains_correct_stats(mock_get_settings, mock_post):
    """消息格式包含正确的统计信息"""
    settings = MagicMock()
    settings.WECHAT_WEBHOOK = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=test"
    mock_get_settings.return_value = settings

    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_post.return_value = mock_resp

    send_wechat_notification(SAMPLE_RESULTS, 65.3)

    call_kwargs = mock_post.call_args
    payload = call_kwargs.kwargs.get("json") or call_kwargs[1].get("json")
    content = payload["markdown"]["content"]

    # 总文章数 = 5 + 3 + 0 = 8
    assert "**8**" in content
    # 成功网站数 2/3
    assert "**2/3**" in content
    # 总耗时
    assert "**65.3**" in content
    # 各网站名称
    assert "马士基" in content
    assert "中远海运" in content
    assert "德迅物流" in content
