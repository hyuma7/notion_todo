"""
Notion API連携モジュール
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, date
from notion_client import Client
from notion_client.errors import APIResponseError
import logging

from .config import config

logger = logging.getLogger(__name__)


class NotionService:
    """Notion APIとの連携を管理するサービスクラス"""

    def __init__(self):
        """Notion クライアントの初期化"""
        self.client = Client(auth=config.NOTION_API_KEY)
        self.goal_master_db_id = config.NOTION_GOAL_MASTER_DB_ID
        self.weekly_tracker_db_id = config.NOTION_WEEKLY_TRACKER_DB_ID
        self.daily_task_db_id = config.NOTION_DAILY_TASK_DB_ID
        self.task_master_db_id = config.NOTION_TASK_MASTER_DB_ID

    # ============================================================
    # 目標マスタDB関連
    # ============================================================

    def get_all_goals(self) -> List[Dict[str, Any]]:
        """
        すべての目標を取得

        Returns:
            List[Dict[str, Any]]: 目標のリスト
        """
        try:
            response = self.client.databases.query(
                database_id=self.goal_master_db_id
            )
            return response.get("results", [])
        except APIResponseError as e:
            logger.error(f"目標マスタDB取得エラー: {e}")
            raise

    def get_goals_by_category(self, category: str) -> List[Dict[str, Any]]:
        """
        カテゴリ別に目標を取得

        Args:
            category: カテゴリ名（"筋トレ" / "金稼ぎ" / "読書"）

        Returns:
            List[Dict[str, Any]]: 目標のリスト
        """
        try:
            response = self.client.databases.query(
                database_id=self.goal_master_db_id,
                filter={
                    "property": "カテゴリ",
                    "select": {
                        "equals": category
                    }
                }
            )
            return response.get("results", [])
        except APIResponseError as e:
            logger.error(f"カテゴリ別目標取得エラー: {e}")
            raise

    # ============================================================
    # 週次トラッカーDB関連
    # ============================================================

    def get_or_create_weekly_tracker(
        self,
        week_id: str,
        start_date: date,
        end_date: date
    ) -> Dict[str, Any]:
        """
        週次トラッカーを取得または作成

        Args:
            week_id: 週ID（例: "2025-W47"）
            start_date: 週の開始日
            end_date: 週の終了日

        Returns:
            Dict[str, Any]: 週次トラッカーページ
        """
        # 既存のトラッカーを検索
        try:
            response = self.client.databases.query(
                database_id=self.weekly_tracker_db_id,
                filter={
                    "property": "週ID",
                    "title": {
                        "equals": week_id
                    }
                }
            )

            results = response.get("results", [])
            if results:
                logger.info(f"既存の週次トラッカーを取得: {week_id}")
                return results[0]

            # 存在しない場合は新規作成
            logger.info(f"新しい週次トラッカーを作成: {week_id}")
            return self._create_weekly_tracker(week_id, start_date, end_date)

        except APIResponseError as e:
            logger.error(f"週次トラッカー取得/作成エラー: {e}")
            raise

    def _create_weekly_tracker(
        self,
        week_id: str,
        start_date: date,
        end_date: date
    ) -> Dict[str, Any]:
        """
        週次トラッカーを新規作成

        Args:
            week_id: 週ID
            start_date: 週の開始日
            end_date: 週の終了日

        Returns:
            Dict[str, Any]: 作成された週次トラッカーページ
        """
        properties = {
            "週ID": {"title": [{"text": {"content": week_id}}]},
            "開始日": {"date": {"start": start_date.isoformat()}},
            "終了日": {"date": {"start": end_date.isoformat()}},
            "ジム回数": {"number": 0},
            "プロテイン朝": {"number": 0},
            "プロテイン夜": {"number": 0},
            "朝バナナ": {"number": 0},
            "HP案件獲得": {"number": 0},
            "転職成立": {"number": 0},
            "いおり紹介": {"number": 0},
            "オフ会参加": {"number": 0},
            "カフェ読書": {"number": 0},
            "寝る前読書": {"number": 0},
            "ステータス": {"select": {"name": "進行中"}}
        }

        return self.client.pages.create(
            parent={"database_id": self.weekly_tracker_db_id},
            properties=properties
        )

    def update_weekly_progress(
        self,
        page_id: str,
        updates: Dict[str, int]
    ) -> Dict[str, Any]:
        """
        週次進捗を更新

        Args:
            page_id: ページID
            updates: 更新する項目と値のDict（例: {"ジム回数": 1}）

        Returns:
            Dict[str, Any]: 更新されたページ
        """
        properties = {}
        for key, value in updates.items():
            properties[key] = {"number": value}

        try:
            return self.client.pages.update(
                page_id=page_id,
                properties=properties
            )
        except APIResponseError as e:
            logger.error(f"週次進捗更新エラー: {e}")
            raise

    # ============================================================
    # 日次タスクDB関連
    # ============================================================

    def create_daily_task_page(
        self,
        date_obj: date,
        week_id: str,
        week_page_id: str,
        content_blocks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        日次タスクページを作成

        Args:
            date_obj: 日付
            week_id: 週ID
            week_page_id: 週次トラッカーのページID
            content_blocks: ページ内コンテンツのブロックリスト

        Returns:
            Dict[str, Any]: 作成されたページ
        """
        # 曜日を取得
        weekday_names = ["月", "火", "水", "木", "金", "土", "日"]
        weekday = weekday_names[date_obj.weekday()]

        title = f"{date_obj.strftime('%Y/%m/%d')} ({weekday})"

        properties = {
            "タイトル": {"title": [{"text": {"content": title}}]},
            "日付": {"date": {"start": date_obj.isoformat()}},
            "ステータス": {"select": {"name": "進行中"}}
        }

        # 週次トラッカーへのリレーション（プロパティ名を確認して設定）
        # properties["週ID"] = {"relation": [{"id": week_page_id}]}

        try:
            return self.client.pages.create(
                parent={"database_id": self.daily_task_db_id},
                properties=properties,
                children=content_blocks
            )
        except APIResponseError as e:
            logger.error(f"日次タスクページ作成エラー: {e}")
            raise

    def check_daily_page_exists(self, date_obj: date) -> Optional[str]:
        """
        指定日の日次ページが既に存在するか確認

        Args:
            date_obj: 確認する日付

        Returns:
            Optional[str]: 存在する場合はページID、存在しない場合はNone
        """
        try:
            response = self.client.databases.query(
                database_id=self.daily_task_db_id,
                filter={
                    "property": "日付",
                    "date": {
                        "equals": date_obj.isoformat()
                    }
                }
            )

            results = response.get("results", [])
            if results:
                return results[0]["id"]
            return None

        except APIResponseError as e:
            logger.error(f"日次ページ存在確認エラー: {e}")
            raise

    # ============================================================
    # タスクマスタDB関連
    # ============================================================

    def get_incomplete_tasks(self) -> List[Dict[str, Any]]:
        """
        未完了のタスクを取得

        Returns:
            List[Dict[str, Any]]: タスクのリスト
        """
        try:
            response = self.client.databases.query(
                database_id=self.task_master_db_id,
                filter={
                    "or": [
                        {"property": "ステータス", "select": {"equals": "△進行中"}},
                        {"property": "ステータス", "select": {"equals": "▲未着手"}},
                    ]
                },
                sorts=[
                    {"property": "期限", "direction": "ascending"},
                    {"property": "優先度", "direction": "descending"}
                ]
            )
            return response.get("results", [])
        except APIResponseError as e:
            logger.error(f"未完了タスク取得エラー: {e}")
            raise

    def create_task(
        self,
        task_name: str,
        category: str,
        estimated_hours: Optional[float] = None,
        deadline: Optional[date] = None,
        priority: str = "中",
        status: str = "▲未着手"
    ) -> Dict[str, Any]:
        """
        タスクを作成

        Args:
            task_name: タスク名
            category: カテゴリ
            estimated_hours: 予定工数
            deadline: 期限
            priority: 優先度
            status: ステータス

        Returns:
            Dict[str, Any]: 作成されたタスク
        """
        properties = {
            "タスク名": {"title": [{"text": {"content": task_name}}]},
            "カテゴリ": {"select": {"name": category}},
            "優先度": {"select": {"name": priority}},
            "ステータス": {"select": {"name": status}}
        }

        if estimated_hours is not None:
            properties["予定工数"] = {"number": estimated_hours}

        if deadline is not None:
            properties["期限"] = {"date": {"start": deadline.isoformat()}}

        try:
            return self.client.pages.create(
                parent={"database_id": self.task_master_db_id},
                properties=properties
            )
        except APIResponseError as e:
            logger.error(f"タスク作成エラー: {e}")
            raise

    # ============================================================
    # ユーティリティ
    # ============================================================

    def append_blocks_to_page(
        self,
        page_id: str,
        blocks: List[Dict[str, Any]]
    ) -> None:
        """
        ページにブロックを追加

        Args:
            page_id: ページID
            blocks: 追加するブロックのリスト
        """
        try:
            self.client.blocks.children.append(
                block_id=page_id,
                children=blocks
            )
        except APIResponseError as e:
            logger.error(f"ブロック追加エラー: {e}")
            raise


# シングルトンとして利用
notion_service = NotionService()
