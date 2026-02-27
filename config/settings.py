from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 豆包大模型
    DOUBAO_API_KEY: str = ""
    DOUBAO_MODEL: str = "doubao-1.5-pro-32k"
    DOUBAO_BASE_URL: str = "https://ark.cn-beijing.volces.com/api/v3"

    # 上传（默认指向测试服务器，生产环境在 .env 中覆盖）
    UPLOAD_URL: str = "http://localhost:5088/news/upload/text"
    UPLOAD_TOKEN: str = "news_639123416323x"

    # 企业微信
    WECHAT_WEBHOOK: str = ""

    # 浏览器
    HEADLESS: bool = True
    PAGE_TIMEOUT: int = 30000
    WAIT_AFTER_LOAD: int = 2

    # 采集
    MAX_ARTICLES_PER_SITE: int = 20
    RETRY_TIMES: int = 2

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


_settings = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
