from unittest.mock import patch, MagicMock
from src.uploader import send_data, check_is_existed


def _make_settings(**overrides):
    defaults = {
        "UPLOAD_URL": "http://example.com/news/upload/text",
        "UPLOAD_TOKEN": "test-token-123",
    }
    defaults.update(overrides)
    mock_settings = MagicMock()
    for k, v in defaults.items():
        setattr(mock_settings, k, v)
    return mock_settings


class TestSendData:

    @patch("src.uploader.get_settings")
    def test_skip_when_upload_url_empty(self, mock_get_settings):
        mock_get_settings.return_value = _make_settings(UPLOAD_URL="")
        result = send_data(
            content_list=["test"], source="src", link_url="http://x.com",
            pub_date="2025-01-01",
        )
        assert result is True

    @patch("src.uploader.requests.post")
    @patch("src.uploader.get_settings")
    def test_upload_success(self, mock_get_settings, mock_post):
        mock_get_settings.return_value = _make_settings()
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_post.return_value = mock_resp

        result = send_data(
            content_list=["标题内容"], source="test_src",
            link_url="http://example.com", pub_date="2025-01-01",
        )
        assert result is True
        mock_post.assert_called_once()

    @patch("src.uploader.requests.post")
    @patch("src.uploader.get_settings")
    def test_upload_failure_returns_false(self, mock_get_settings, mock_post):
        mock_get_settings.return_value = _make_settings()
        mock_post.side_effect = ConnectionError("network error")

        result = send_data(
            content_list=["test"], source="src", link_url="http://x.com",
            pub_date="2025-01-01",
        )
        assert result is False

    @patch("src.uploader.requests.post")
    @patch("src.uploader.get_settings")
    def test_correct_payload_format(self, mock_get_settings, mock_post):
        mock_get_settings.return_value = _make_settings(
            UPLOAD_URL="http://example.com/upload",
            UPLOAD_TOKEN="my-token",
        )
        mock_resp = MagicMock()
        mock_resp.raise_for_status.return_value = None
        mock_post.return_value = mock_resp

        send_data(
            content_list=["新闻标题新闻内容"],
            source="5688",
            link_url="http://example.com/news",
            pub_date="2025-01-01",
        )

        call_kwargs = mock_post.call_args
        payload = call_kwargs.kwargs.get("json") or call_kwargs[1].get("json")
        assert payload["source"] == "5688"
        assert payload["content_list"] == ["新闻标题新闻内容"]
        assert payload["mode"] == "news"
        assert payload["info_type"] == "新闻"
        assert payload["link_url"] == "http://example.com/news"
        assert payload["pub_date"] == "2025-01-01"

        headers = call_kwargs.kwargs.get("headers") or call_kwargs[1].get("headers")
        assert headers["Authorization"] == "Bearer my-token"


class TestCheckIsExisted:

    @patch("src.uploader.get_settings")
    def test_skip_when_url_empty(self, mock_get_settings):
        mock_get_settings.return_value = _make_settings(UPLOAD_URL="")
        assert check_is_existed("src", "content") is False

    @patch("src.uploader.requests.post")
    @patch("src.uploader.get_settings")
    def test_existed_returns_true(self, mock_get_settings, mock_post):
        mock_get_settings.return_value = _make_settings()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"is_existed": True}
        mock_post.return_value = mock_resp

        assert check_is_existed("src", "content") is True

    @patch("src.uploader.requests.post")
    @patch("src.uploader.get_settings")
    def test_not_existed_returns_false(self, mock_get_settings, mock_post):
        mock_get_settings.return_value = _make_settings()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"is_existed": False}
        mock_post.return_value = mock_resp

        assert check_is_existed("src", "content") is False

    @patch("src.uploader.requests.post")
    @patch("src.uploader.get_settings")
    def test_request_error_returns_false(self, mock_get_settings, mock_post):
        mock_get_settings.return_value = _make_settings()
        mock_post.side_effect = ConnectionError("fail")

        assert check_is_existed("src", "content") is False
