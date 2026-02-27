import logging
import os
import time
from pathlib import Path

from playwright.sync_api import sync_playwright, Browser, Page

from config.settings import get_settings

logger = logging.getLogger(__name__)


class BrowserManager:
    """Playwright 浏览器管理器，支持 context manager"""

    def __init__(self):
        self._playwright = None
        self._browser: Browser | None = None

    def __enter__(self):
        s = get_settings()
        self._playwright = sync_playwright().start()
        launch_kwargs = {"headless": s.HEADLESS}
        chromium_path = self._find_chromium()
        if chromium_path:
            launch_kwargs["executable_path"] = chromium_path
        # 注入本地库路径，确保 chromium 子进程能找到依赖
        local_lib = Path.home() / "local_libs" / "extracted" / "usr" / "lib" / "x86_64-linux-gnu"
        if local_lib.is_dir():
            env = os.environ.copy()
            current = env.get("LD_LIBRARY_PATH", "")
            lib_str = str(local_lib)
            if lib_str not in current:
                env["LD_LIBRARY_PATH"] = f"{lib_str}:{current}" if current else lib_str
            launch_kwargs["env"] = env
        self._browser = self._playwright.chromium.launch(**launch_kwargs)
        return self

    @staticmethod
    def _find_chromium() -> str | None:
        """查找已安装的 Chromium 可执行文件。"""
        pw_dir = Path.home() / ".cache" / "ms-playwright"
        for chrome_dir in sorted(pw_dir.glob("chromium-*/chrome-linux/chrome"), reverse=True):
            if chrome_dir.exists():
                return str(chrome_dir)
        return None


    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()
        return False

    def get_page_html(self, url: str) -> str:
        """获取页面完整 HTML

        1. 创建新 context + page（避免 cookie 干扰）
        2. 设置 timeout (PAGE_TIMEOUT)
        3. page.goto(url, wait_until="domcontentloaded")
        4. 等待 WAIT_AFTER_LOAD 秒（让 JS 渲染）
        5. 返回 page.content()
        6. 关闭 context
        异常时 log 错误并 re-raise
        """
        s = get_settings()
        context = self._browser.new_context()
        page: Page = context.new_page()
        try:
            page.set_default_timeout(s.PAGE_TIMEOUT)
            logger.info("正在获取页面: %s", url)
            page.goto(url, wait_until="domcontentloaded")
            time.sleep(s.WAIT_AFTER_LOAD)
            html = page.content()
            logger.info("页面获取成功: %s (长度 %d)", url, len(html))
            return html
        except Exception:
            logger.error("页面获取失败: %s", url, exc_info=True)
            raise
        finally:
            context.close()
