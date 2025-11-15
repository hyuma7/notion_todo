"""
環境変数とアプリケーション設定の管理
"""

import os
from typing import Optional
from dotenv import load_dotenv
import pytz

# .envファイルを読み込み
load_dotenv()


class Config:
    """アプリケーション設定クラス"""

    # Notion API設定
    NOTION_API_KEY: str = os.getenv("NOTION_API_KEY", "")
    NOTION_GOAL_MASTER_DB_ID: str = os.getenv("NOTION_GOAL_MASTER_DB_ID", "")
    NOTION_WEEKLY_TRACKER_DB_ID: str = os.getenv("NOTION_WEEKLY_TRACKER_DB_ID", "")
    NOTION_DAILY_TASK_DB_ID: str = os.getenv("NOTION_DAILY_TASK_DB_ID", "")
    NOTION_TASK_MASTER_DB_ID: str = os.getenv("NOTION_TASK_MASTER_DB_ID", "")

    # DeepSeek API設定
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_API_BASE_URL: str = os.getenv("DEEPSEEK_API_BASE_URL", "https://api.deepseek.com/v1")
    DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    # Google Calendar API設定
    GOOGLE_CALENDAR_CREDENTIALS_PATH: str = os.getenv(
        "GOOGLE_CALENDAR_CREDENTIALS_PATH",
        "./credentials.json"
    )
    GOOGLE_CALENDAR_TOKEN_PATH: str = os.getenv(
        "GOOGLE_CALENDAR_TOKEN_PATH",
        "./token.json"
    )
    GOOGLE_CALENDAR_ID: str = os.getenv("GOOGLE_CALENDAR_ID", "primary")

    # タイムゾーン設定
    TIMEZONE: str = os.getenv("TIMEZONE", "Asia/Tokyo")

    # デイリーページ生成時刻
    DAILY_PAGE_HOUR: int = int(os.getenv("DAILY_PAGE_HOUR", "7"))
    DAILY_PAGE_MINUTE: int = int(os.getenv("DAILY_PAGE_MINUTE", "0"))

    # 週次レビュー生成時刻（日曜日）
    WEEKLY_REVIEW_HOUR: int = int(os.getenv("WEEKLY_REVIEW_HOUR", "21"))
    WEEKLY_REVIEW_MINUTE: int = int(os.getenv("WEEKLY_REVIEW_MINUTE", "0"))

    # ログレベル
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    @classmethod
    def get_timezone(cls) -> pytz.timezone:
        """タイムゾーンオブジェクトを取得"""
        return pytz.timezone(cls.TIMEZONE)

    @classmethod
    def validate(cls) -> tuple[bool, list[str]]:
        """
        設定の検証

        Returns:
            tuple[bool, list[str]]: (検証結果, エラーメッセージリスト)
        """
        errors = []

        # 必須項目のチェック
        if not cls.NOTION_API_KEY:
            errors.append("NOTION_API_KEY が設定されていません")

        if not cls.NOTION_GOAL_MASTER_DB_ID:
            errors.append("NOTION_GOAL_MASTER_DB_ID が設定されていません")

        if not cls.NOTION_WEEKLY_TRACKER_DB_ID:
            errors.append("NOTION_WEEKLY_TRACKER_DB_ID が設定されていません")

        if not cls.NOTION_DAILY_TASK_DB_ID:
            errors.append("NOTION_DAILY_TASK_DB_ID が設定されていません")

        if not cls.NOTION_TASK_MASTER_DB_ID:
            errors.append("NOTION_TASK_MASTER_DB_ID が設定されていません")

        if not cls.DEEPSEEK_API_KEY:
            errors.append("DEEPSEEK_API_KEY が設定されていません")

        # 時刻の妥当性チェック
        if not (0 <= cls.DAILY_PAGE_HOUR < 24):
            errors.append("DAILY_PAGE_HOUR は 0-23 の範囲で設定してください")

        if not (0 <= cls.DAILY_PAGE_MINUTE < 60):
            errors.append("DAILY_PAGE_MINUTE は 0-59 の範囲で設定してください")

        if not (0 <= cls.WEEKLY_REVIEW_HOUR < 24):
            errors.append("WEEKLY_REVIEW_HOUR は 0-23 の範囲で設定してください")

        if not (0 <= cls.WEEKLY_REVIEW_MINUTE < 60):
            errors.append("WEEKLY_REVIEW_MINUTE は 0-59 の範囲で設定してください")

        return len(errors) == 0, errors


# シングルトンとして利用
config = Config()
