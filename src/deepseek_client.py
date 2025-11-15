"""
DeepSeek API連携モジュール
"""

from typing import Dict, List, Optional, Any
import logging
from openai import OpenAI

from .config import config

logger = logging.getLogger(__name__)


class DeepSeekService:
    """DeepSeek APIとの連携を管理するサービスクラス"""

    def __init__(self):
        """DeepSeek クライアントの初期化"""
        self.client = OpenAI(
            api_key=config.DEEPSEEK_API_KEY,
            base_url=config.DEEPSEEK_API_BASE_URL
        )
        self.model = config.DEEPSEEK_MODEL

    def generate_daily_suggestions(
        self,
        weekly_progress: Dict[str, Any],
        incomplete_tasks: List[Dict[str, Any]],
        calendar_events: List[str]
    ) -> str:
        """
        日次のAI提案を生成

        Args:
            weekly_progress: 週次進捗データ
            incomplete_tasks: 未完了タスクリスト
            calendar_events: Googleカレンダーの予定リスト

        Returns:
            str: AI生成の提案テキスト
        """
        # プロンプト作成
        prompt = self._create_daily_prompt(
            weekly_progress,
            incomplete_tasks,
            calendar_events
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "あなたはHyumaの週次目標達成をサポートするAIアシスタントです。"
                            "進捗状況を分析し、具体的で実行可能なアドバイスを提供してください。"
                            "口調は親しみやすく、しかし的確に。"
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=500
            )

            suggestion = response.choices[0].message.content
            logger.info("日次提案を生成しました")
            return suggestion

        except Exception as e:
            logger.error(f"DeepSeek API エラー: {e}")
            return "AI提案の生成に失敗しました。手動で今日のタスクを確認してください。"

    def _create_daily_prompt(
        self,
        weekly_progress: Dict[str, Any],
        incomplete_tasks: List[Dict[str, Any]],
        calendar_events: List[str]
    ) -> str:
        """
        日次提案用のプロンプトを作成

        Args:
            weekly_progress: 週次進捗
            incomplete_tasks: 未完了タスク
            calendar_events: カレンダー予定

        Returns:
            str: プロンプト
        """
        prompt = "# 今週の進捗状況\n\n"

        # 筋トレ進捗
        prompt += "## 筋トレ\n"
        prompt += f"- ジム: {weekly_progress.get('ジム回数', 0)}/2回\n"
        prompt += f"- プロテイン朝: {weekly_progress.get('プロテイン朝', 0)}/7回\n"
        prompt += f"- プロテイン夜: {weekly_progress.get('プロテイン夜', 0)}/7回\n"
        prompt += f"- 朝バナナ: {weekly_progress.get('朝バナナ', 0)}/7回\n\n"

        # 金稼ぎ進捗
        prompt += "## 金稼ぎ\n"
        prompt += f"- HP案件獲得: {weekly_progress.get('HP案件獲得', 0)}/3件\n"
        prompt += f"- 転職成立: {weekly_progress.get('転職成立', 0)}/3件\n"
        prompt += f"- いおり紹介: {weekly_progress.get('いおり紹介', 0)}/5人\n"
        prompt += f"- オフ会参加: {weekly_progress.get('オフ会参加', 0)}/4回\n\n"

        # 読書進捗
        prompt += "## 読書\n"
        prompt += f"- カフェ読書: {weekly_progress.get('カフェ読書', 0)}/2回\n"
        prompt += f"- 寝る前読書: {weekly_progress.get('寝る前読書', 0)}/7回\n\n"

        # 未完了タスク
        if incomplete_tasks:
            prompt += "# 未完了タスク\n\n"
            for i, task in enumerate(incomplete_tasks[:5], 1):  # 上位5件
                task_name = self._extract_title(task)
                deadline = self._extract_date(task, "期限")
                prompt += f"{i}. {task_name}"
                if deadline:
                    prompt += f" (期限: {deadline})"
                prompt += "\n"
            prompt += "\n"

        # カレンダー予定
        if calendar_events:
            prompt += "# 今日のカレンダー予定\n\n"
            for event in calendar_events:
                prompt += f"- {event}\n"
            prompt += "\n"

        prompt += (
            "# 指示\n\n"
            "上記の情報を基に、今日Hyumaが優先すべきタスクと具体的なアドバイスを"
            "3-5個の箇条書きで提案してください。\n"
            "遅れている項目があれば、どう挽回するか具体的に示してください。"
        )

        return prompt

    def generate_weekly_review(
        self,
        weekly_progress: Dict[str, Any],
        completed_tasks: List[Dict[str, Any]],
        week_id: str
    ) -> str:
        """
        週次レビューを生成

        Args:
            weekly_progress: 週次進捗データ
            completed_tasks: 完了タスクリスト
            week_id: 週ID

        Returns:
            str: AI生成の週次レビュー
        """
        prompt = self._create_weekly_review_prompt(
            weekly_progress,
            completed_tasks,
            week_id
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "あなたはHyumaの週次目標達成をサポートするAIアシスタントです。"
                            "週の振り返りと来週への改善提案を行ってください。"
                            "達成できたことは褒め、課題は建設的にフィードバックしてください。"
                        )
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=800
            )

            review = response.choices[0].message.content
            logger.info(f"週次レビューを生成しました: {week_id}")
            return review

        except Exception as e:
            logger.error(f"DeepSeek API エラー: {e}")
            return "週次レビューの生成に失敗しました。"

    def _create_weekly_review_prompt(
        self,
        weekly_progress: Dict[str, Any],
        completed_tasks: List[Dict[str, Any]],
        week_id: str
    ) -> str:
        """
        週次レビュー用のプロンプトを作成

        Args:
            weekly_progress: 週次進捗
            completed_tasks: 完了タスク
            week_id: 週ID

        Returns:
            str: プロンプト
        """
        prompt = f"# {week_id} の週次レビュー\n\n"

        # 進捗サマリー
        prompt += "## 達成状況\n\n"

        prompt += "### 筋トレ\n"
        prompt += f"- ジム: {weekly_progress.get('ジム回数', 0)}/2回\n"
        prompt += f"- プロテイン朝: {weekly_progress.get('プロテイン朝', 0)}/7回\n"
        prompt += f"- プロテイン夜: {weekly_progress.get('プロテイン夜', 0)}/7回\n"
        prompt += f"- 朝バナナ: {weekly_progress.get('朝バナナ', 0)}/7回\n\n"

        prompt += "### 金稼ぎ\n"
        prompt += f"- HP案件獲得: {weekly_progress.get('HP案件獲得', 0)}/3件 (月次目標)\n"
        prompt += f"- 転職成立: {weekly_progress.get('転職成立', 0)}/3件 (月次目標)\n"
        prompt += f"- いおり紹介: {weekly_progress.get('いおり紹介', 0)}/5人 (月次目標)\n"
        prompt += f"- オフ会参加: {weekly_progress.get('オフ会参加', 0)}/4回\n\n"

        prompt += "### 読書\n"
        prompt += f"- カフェ読書: {weekly_progress.get('カフェ読書', 0)}/2回\n"
        prompt += f"- 寝る前読書: {weekly_progress.get('寝る前読書', 0)}/7回\n\n"

        # 完了タスク
        if completed_tasks:
            prompt += "## 完了したタスク\n\n"
            for task in completed_tasks[:10]:
                task_name = self._extract_title(task)
                prompt += f"- {task_name}\n"
            prompt += "\n"

        prompt += (
            "# 指示\n\n"
            "以下の形式で週次レビューを作成してください：\n\n"
            "1. **今週の成果**: 達成できたことを3つ挙げる\n"
            "2. **課題と改善点**: 未達成の項目と原因分析\n"
            "3. **来週へのアクションプラン**: 具体的な改善策を3-5個提案\n"
            "4. **一言メッセージ**: Hyumaへの励ましの言葉\n"
        )

        return prompt

    @staticmethod
    def _extract_title(page: Dict[str, Any]) -> str:
        """
        NotionページからタイトルPropertiesを抽出

        Args:
            page: Notionページオブジェクト

        Returns:
            str: タイトル
        """
        properties = page.get("properties", {})

        # タイトルプロパティを探す
        for prop_name, prop_value in properties.items():
            if prop_value.get("type") == "title":
                title_array = prop_value.get("title", [])
                if title_array:
                    return title_array[0].get("text", {}).get("content", "無題")

        return "無題"

    @staticmethod
    def _extract_date(page: Dict[str, Any], prop_name: str) -> Optional[str]:
        """
        NotionページからDate propertyを抽出

        Args:
            page: Notionページオブジェクト
            prop_name: プロパティ名

        Returns:
            Optional[str]: 日付文字列
        """
        properties = page.get("properties", {})
        date_prop = properties.get(prop_name, {})

        if date_prop.get("type") == "date":
            date_obj = date_prop.get("date")
            if date_obj:
                return date_obj.get("start")

        return None


# シングルトンとして利用
deepseek_service = DeepSeekService()
