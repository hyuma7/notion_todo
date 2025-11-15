"""
日次ページ自動生成モジュール
"""

from typing import Dict, List, Any
from datetime import datetime, date, timedelta
import logging

from .config import config
from .notion_client import notion_service
from .deepseek_client import deepseek_service

logger = logging.getLogger(__name__)


class DailyPageGenerator:
    """日次ページ生成を管理するクラス"""

    def __init__(self):
        """初期化"""
        self.notion = notion_service
        self.deepseek = deepseek_service
        self.tz = config.get_timezone()

    def generate_daily_page(self, target_date: date = None) -> Dict[str, Any]:
        """
        日次ページを生成

        Args:
            target_date: 対象日付（Noneの場合は今日）

        Returns:
            Dict[str, Any]: 生成されたページ情報
        """
        # 対象日付の決定
        if target_date is None:
            target_date = datetime.now(self.tz).date()

        logger.info(f"日次ページ生成開始: {target_date}")

        # 既存ページの確認
        existing_page_id = self.notion.check_daily_page_exists(target_date)
        if existing_page_id:
            logger.warning(f"日次ページは既に存在します: {target_date}")
            return {"status": "already_exists", "page_id": existing_page_id}

        # 週IDと週の範囲を計算
        week_id, week_start, week_end = self._calculate_week_info(target_date)

        # 週次トラッカーを取得または作成
        weekly_tracker = self.notion.get_or_create_weekly_tracker(
            week_id,
            week_start,
            week_end
        )

        # 週次進捗データを取得
        weekly_progress = self._extract_weekly_progress(weekly_tracker)

        # 未完了タスクを取得
        incomplete_tasks = self.notion.get_incomplete_tasks()

        # Googleカレンダー予定を取得（Phase 2で実装予定）
        calendar_events = []  # TODO: Phase 2で実装

        # AI提案を生成
        ai_suggestion = self.deepseek.generate_daily_suggestions(
            weekly_progress,
            incomplete_tasks,
            calendar_events
        )

        # ページコンテンツを生成
        content_blocks = self._create_page_content(
            target_date,
            week_id,
            week_start,
            week_end,
            weekly_progress,
            incomplete_tasks,
            calendar_events,
            ai_suggestion
        )

        # 日次ページを作成
        daily_page = self.notion.create_daily_task_page(
            target_date,
            week_id,
            weekly_tracker["id"],
            content_blocks
        )

        logger.info(f"日次ページ生成完了: {target_date}")

        return {
            "status": "created",
            "page_id": daily_page["id"],
            "url": daily_page["url"],
            "date": target_date.isoformat(),
            "week_id": week_id
        }

    def _calculate_week_info(self, target_date: date) -> tuple[str, date, date]:
        """
        週情報を計算（ISO週番号、月曜開始）

        Args:
            target_date: 対象日付

        Returns:
            tuple[str, date, date]: (週ID, 週開始日, 週終了日)
        """
        # ISO週番号を取得
        iso_year, iso_week, iso_weekday = target_date.isocalendar()

        # 週ID作成
        week_id = f"{iso_year}-W{iso_week:02d}"

        # その週の月曜日を計算
        week_start = target_date - timedelta(days=iso_weekday - 1)

        # その週の日曜日を計算
        week_end = week_start + timedelta(days=6)

        return week_id, week_start, week_end

    def _extract_weekly_progress(self, weekly_tracker: Dict[str, Any]) -> Dict[str, int]:
        """
        週次トラッカーから進捗データを抽出

        Args:
            weekly_tracker: 週次トラッカーページ

        Returns:
            Dict[str, int]: 進捗データ
        """
        properties = weekly_tracker.get("properties", {})

        progress = {}
        number_props = [
            "ジム回数", "プロテイン朝", "プロテイン夜", "朝バナナ",
            "HP案件獲得", "転職成立", "いおり紹介", "オフ会参加",
            "カフェ読書", "寝る前読書"
        ]

        for prop_name in number_props:
            prop = properties.get(prop_name, {})
            if prop.get("type") == "number":
                progress[prop_name] = prop.get("number", 0) or 0

        return progress

    def _create_page_content(
        self,
        target_date: date,
        week_id: str,
        week_start: date,
        week_end: date,
        weekly_progress: Dict[str, int],
        incomplete_tasks: List[Dict[str, Any]],
        calendar_events: List[str],
        ai_suggestion: str
    ) -> List[Dict[str, Any]]:
        """
        ページコンテンツのブロックリストを作成

        Args:
            target_date: 対象日付
            week_id: 週ID
            week_start: 週開始日
            week_end: 週終了日
            weekly_progress: 週次進捗
            incomplete_tasks: 未完了タスク
            calendar_events: カレンダー予定
            ai_suggestion: AI提案

        Returns:
            List[Dict[str, Any]]: Notionブロックのリスト
        """
        blocks = []

        # ヘッダー情報
        blocks.append({
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {
                        "type": "text",
                        "text": {
                            "content": f"週: {week_id} ({week_start.strftime('%Y/%m/%d')} ~ {week_end.strftime('%Y/%m/%d')})"
                        }
                    }
                ]
            }
        })

        blocks.append({
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {
                        "type": "text",
                        "text": {
                            "content": f"生成日時: {datetime.now(self.tz).strftime('%Y/%m/%d %H:%M')}"
                        }
                    }
                ]
            }
        })

        blocks.append({"object": "block", "type": "divider", "divider": {}})

        # 今日のタスク
        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": "今日のタスク"}}]
            }
        })

        if incomplete_tasks:
            for task in incomplete_tasks[:5]:  # 上位5件
                task_name = self._extract_task_name(task)
                blocks.append({
                    "object": "block",
                    "type": "to_do",
                    "to_do": {
                        "rich_text": [{"type": "text", "text": {"content": task_name}}],
                        "checked": False
                    }
                })
        else:
            blocks.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": "タスクはありません"}}]
                }
            })

        blocks.append({"object": "block", "type": "divider", "divider": {}})

        # 今週の目標進捗
        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": "今週の目標進捗"}}]
            }
        })

        # 筋トレ
        blocks.append({
            "object": "block",
            "type": "heading_3",
            "heading_3": {
                "rich_text": [{"type": "text", "text": {"content": "筋トレ"}}]
            }
        })

        gym_count = weekly_progress.get("ジム回数", 0)
        protein_am = weekly_progress.get("プロテイン朝", 0)
        protein_pm = weekly_progress.get("プロテイン夜", 0)
        banana = weekly_progress.get("朝バナナ", 0)

        blocks.append(self._create_checkbox_block(f"ジム {gym_count}/2回", gym_count >= 2))
        blocks.append(self._create_checkbox_block(f"プロテイン朝 {protein_am}/7回", protein_am >= 7))
        blocks.append(self._create_checkbox_block(f"プロテイン夜 {protein_pm}/7回", protein_pm >= 7))
        blocks.append(self._create_checkbox_block(f"朝バナナ {banana}/7回", banana >= 7))

        # 金稼ぎ
        blocks.append({
            "object": "block",
            "type": "heading_3",
            "heading_3": {
                "rich_text": [{"type": "text", "text": {"content": "金稼ぎ"}}]
            }
        })

        hp_cases = weekly_progress.get("HP案件獲得", 0)
        job_change = weekly_progress.get("転職成立", 0)
        iori_intro = weekly_progress.get("いおり紹介", 0)
        offline_meet = weekly_progress.get("オフ会参加", 0)

        blocks.append(self._create_text_block(f"HP案件: {hp_cases}/3件 (月次目標)"))
        blocks.append(self._create_text_block(f"転職成立: {job_change}/3件 (月次目標)"))
        blocks.append(self._create_text_block(f"いおり紹介: {iori_intro}/5人 (月次目標)"))
        blocks.append(self._create_text_block(f"オフ会参加: {offline_meet}/4回"))

        # 読書
        blocks.append({
            "object": "block",
            "type": "heading_3",
            "heading_3": {
                "rich_text": [{"type": "text", "text": {"content": "読書"}}]
            }
        })

        cafe_reading = weekly_progress.get("カフェ読書", 0)
        night_reading = weekly_progress.get("寝る前読書", 0)

        blocks.append(self._create_checkbox_block(f"カフェ読書 {cafe_reading}/2回", cafe_reading >= 2))
        blocks.append(self._create_checkbox_block(f"寝る前読書 {night_reading}/7回", night_reading >= 7))

        blocks.append({"object": "block", "type": "divider", "divider": {}})

        # Googleカレンダー連携（Phase 2）
        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": "Googleカレンダー連携"}}]
            }
        })

        if calendar_events:
            for event in calendar_events:
                blocks.append(self._create_text_block(f"- {event}"))
        else:
            blocks.append(self._create_text_block("Phase 2で実装予定"))

        blocks.append({"object": "block", "type": "divider", "divider": {}})

        # AI提案
        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": "AI提案"}}]
            }
        })

        # AI提案を段落に分割
        suggestion_lines = ai_suggestion.split("\n")
        for line in suggestion_lines:
            if line.strip():
                blocks.append(self._create_text_block(line))

        return blocks

    @staticmethod
    def _create_text_block(text: str) -> Dict[str, Any]:
        """テキストブロックを作成"""
        return {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [{"type": "text", "text": {"content": text}}]
            }
        }

    @staticmethod
    def _create_checkbox_block(text: str, checked: bool = False) -> Dict[str, Any]:
        """チェックボックスブロックを作成"""
        return {
            "object": "block",
            "type": "to_do",
            "to_do": {
                "rich_text": [{"type": "text", "text": {"content": text}}],
                "checked": checked
            }
        }

    @staticmethod
    def _extract_task_name(task: Dict[str, Any]) -> str:
        """タスク名を抽出"""
        properties = task.get("properties", {})

        for prop_name, prop_value in properties.items():
            if prop_value.get("type") == "title":
                title_array = prop_value.get("title", [])
                if title_array:
                    return title_array[0].get("text", {}).get("content", "無題")

        return "無題"


# シングルトンとして利用
daily_page_generator = DailyPageGenerator()
