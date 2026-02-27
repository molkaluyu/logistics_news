import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

from src.crawler import NewsCrawler


def setup_logging():
    """配置 logging
    - stdout handler（INFO 级别）
    - 文件 handler（logs/crawler_YYYYMMDD.log，DEBUG 级别）
    """
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)

    log_file = logs_dir / f"crawler_{datetime.now().strftime('%Y%m%d')}.log"

    # root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # 格式
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    # stdout
    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setLevel(logging.INFO)
    stdout_handler.setFormatter(fmt)
    root_logger.addHandler(stdout_handler)

    # file
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(fmt)
    root_logger.addHandler(file_handler)


def run_once():
    """单次运行"""
    crawler = NewsCrawler()
    results = crawler.run()
    return results


def run_scheduled():
    """定时运行，默认每天 8:00"""
    from apscheduler.schedulers.blocking import BlockingScheduler

    scheduler = BlockingScheduler()
    scheduler.add_job(run_once, "cron", hour=8, minute=0)

    logging.info("定时任务已启动，每天 08:00 执行采集")
    logging.info("按 Ctrl+C 停止")

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logging.info("定时任务已停止")


def main():
    parser = argparse.ArgumentParser(description="物流新闻采集系统")
    parser.add_argument("--once", action="store_true", help="单次运行后退出")
    args = parser.parse_args()

    setup_logging()

    if args.once:
        run_once()
    else:
        run_scheduled()


if __name__ == "__main__":
    main()
