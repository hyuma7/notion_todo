#!/usr/bin/env python3
"""
日次ページ作成スクリプト

使用方法:
    python scripts/create_daily_page.py              # 今日のページを作成
    python scripts/create_daily_page.py 2025-11-18   # 指定日のページを作成
"""

import sys
import os
from datetime import datetime, date
import logging
import colorlog

# プロジェクトルートをパスに追加
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.config import config
from src.daily_page_generator import daily_page_generator


def setup_logging():
    """ログ設定"""
    handler = colorlog.StreamHandler()
    handler.setFormatter(
        colorlog.ColoredFormatter(
            "%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
            log_colors={
                "DEBUG": "cyan",
                "INFO": "green",
                "WARNING": "yellow",
                "ERROR": "red",
                "CRITICAL": "red,bg_white",
            },
        )
    )

    logger = logging.getLogger()
    logger.addHandler(handler)
    logger.setLevel(getattr(logging, config.LOG_LEVEL))


def main():
    """メイン処理"""
    setup_logging()
    logger = logging.getLogger(__name__)

    # 環境変数の検証
    is_valid, errors = config.validate()
    if not is_valid:
        logger.error("環境変数の検証に失敗しました:")
        for error in errors:
            logger.error(f"  - {error}")
        logger.error("\n.envファイルを確認してください。")
        sys.exit(1)

    # 対象日付の決定
    target_date = None
    if len(sys.argv) > 1:
        try:
            target_date = datetime.strptime(sys.argv[1], "%Y-%m-%d").date()
            logger.info(f"指定された日付: {target_date}")
        except ValueError:
            logger.error(f"日付フォーマットが不正です: {sys.argv[1]}")
            logger.error("正しいフォーマット: YYYY-MM-DD (例: 2025-11-18)")
            sys.exit(1)
    else:
        target_date = datetime.now(config.get_timezone()).date()
        logger.info(f"今日の日付: {target_date}")

    try:
        # 日次ページを生成
        logger.info("=" * 60)
        logger.info("日次ページ生成を開始します")
        logger.info("=" * 60)

        result = daily_page_generator.generate_daily_page(target_date)

        if result["status"] == "created":
            logger.info("=" * 60)
            logger.info("日次ページの生成に成功しました!")
            logger.info("=" * 60)
            logger.info(f"日付: {result['date']}")
            logger.info(f"週ID: {result['week_id']}")
            logger.info(f"ページURL: {result['url']}")
        elif result["status"] == "already_exists":
            logger.warning("=" * 60)
            logger.warning("日次ページは既に存在します")
            logger.warning("=" * 60)
            logger.warning(f"ページID: {result['page_id']}")
        else:
            logger.error("予期しないステータス: " + result["status"])
            sys.exit(1)

    except Exception as e:
        logger.error("=" * 60)
        logger.error("日次ページ生成中にエラーが発生しました")
        logger.error("=" * 60)
        logger.exception(e)
        sys.exit(1)


if __name__ == "__main__":
    main()
