#!/usr/bin/env python3
"""
Slack Bot for Hyuma's Weekly Tracker
Enables schedule updates and task management via Slack messages.
"""

import os
import sys
import logging
from datetime import datetime, date, timedelta
import re
from typing import Optional, Dict, Any

from slack_bolt import App
from slack_bolt.adapter.flask import SlackRequestHandler

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.config import Config
from src.notion_client import NotionService
from src.deepseek_client import DeepSeekService
from src.daily_page_generator import DailyPageGenerator

# Initialize logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Slack app
slack_app = App(
    token=os.environ.get("SLACK_BOT_TOKEN"),
    signing_secret=os.environ.get("SLACK_SIGNING_SECRET")
)

# Initialize services
try:
    config = Config()
    validation_errors = config.validate()
    if validation_errors:
        logger.error(f"Configuration validation failed: {validation_errors}")
        sys.exit(1)

    notion_service = NotionService(config)
    deepseek_service = DeepSeekService(config)
    page_generator = DailyPageGenerator(notion_service, deepseek_service)

    logger.info("Slack bot initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize services: {e}")
    sys.exit(1)


# Helper functions
def parse_progress_update(text: str) -> Optional[Dict[str, int]]:
    """
    Parse progress update from natural language.
    Examples:
    - "ジム 2"
    - "プロテイン朝 1"
    - "HP案件 3"
    """
    updates = {}

    # Define mapping from natural language to property names
    mappings = {
        'ジム': 'gym_count',
        'ジム回数': 'gym_count',
        'プロテイン朝': 'protein_morning',
        'プロテイン夜': 'protein_night',
        '朝バナナ': 'morning_banana',
        'バナナ': 'morning_banana',
        'HP案件': 'hp_cases',
        'HP': 'hp_cases',
        '転職': 'job_placements',
        '転職成立': 'job_placements',
        'いおり紹介': 'referrals',
        '紹介': 'referrals',
        'カフェ読書': 'cafe_reading',
        'カフェ': 'cafe_reading',
        '寝る前読書': 'bedtime_reading',
        '読書': 'bedtime_reading'
    }

    # Try to find patterns like "カテゴリー 数字"
    for key, field_name in mappings.items():
        pattern = rf'{key}\s*[+＋]?\s*(\d+)'
        match = re.search(pattern, text)
        if match:
            updates[field_name] = int(match.group(1))

    return updates if updates else None


def parse_task_creation(text: str) -> Optional[Dict[str, Any]]:
    """
    Parse task creation from natural language.
    Examples:
    - "タスク追加 筋トレメニュー作成"
    - "タスク 読書会の準備 読書"
    """
    # Pattern: タスク追加 or タスク [タスク名] [カテゴリー]
    pattern = r'タスク(?:追加)?\s+(.+?)(?:\s+(筋トレ|金稼ぎ|読書|その他))?$'
    match = re.search(pattern, text)

    if match:
        task_name = match.group(1).strip()
        category = match.group(2) if match.group(2) else 'その他'

        return {
            'task_name': task_name,
            'category': category
        }

    return None


# Slack event handlers
@slack_app.message("こんにちは")
def handle_greeting(message, say):
    """Handle greeting messages"""
    user = message['user']
    say(f"こんにちは <@{user}>さん！\n"
        f"私はHyuma's Weekly Trackerのアシスタントです。\n"
        f"以下のコマンドが使えます：\n\n"
        f"• `進捗` - 今週の進捗を確認\n"
        f"• `タスク` - 未完了タスクを確認\n"
        f"• `ジム 2` - 進捗を更新（例：ジムに2回行った）\n"
        f"• `タスク追加 [タスク名]` - 新しいタスクを追加\n"
        f"• `今日のページ` - 今日のタスクページを生成\n"
        f"• `AI提案` - AIによる提案を取得")


@slack_app.message(re.compile(r'進捗|しんちょく'))
def handle_progress_check(message, say):
    """Check weekly progress"""
    try:
        today = date.today()
        week_id = today.strftime('%Y-W%V')

        # Calculate start and end dates
        year, week = week_id.split('-W')
        year = int(year)
        week_num = int(week)

        jan_1 = date(year, 1, 1)
        days_to_monday = (7 - jan_1.weekday()) % 7
        if days_to_monday == 0 and jan_1.weekday() != 0:
            days_to_monday = 7
        first_monday = jan_1 + timedelta(days=days_to_monday)
        start_date = first_monday + timedelta(weeks=week_num - 1)
        end_date = start_date + timedelta(days=6)

        weekly_page = notion_service.get_or_create_weekly_tracker(
            week_id, start_date, end_date
        )

        props = weekly_page.get('properties', {})

        response = f"📊 *今週の進捗* ({week_id})\n\n"
        response += f"🏋️ ジム回数: {props.get('ジム回数', {}).get('number', 0)}\n"
        response += f"🥛 プロテイン朝: {props.get('プロテイン朝', {}).get('number', 0)}\n"
        response += f"🥛 プロテイン夜: {props.get('プロテイン夜', {}).get('number', 0)}\n"
        response += f"🍌 朝バナナ: {props.get('朝バナナ', {}).get('number', 0)}\n"
        response += f"💼 HP案件獲得: {props.get('HP案件獲得', {}).get('number', 0)}\n"
        response += f"🎯 転職成立: {props.get('転職成立', {}).get('number', 0)}\n"
        response += f"🤝 いおり紹介: {props.get('いおり紹介', {}).get('number', 0)}\n"
        response += f"☕ カフェ読書: {props.get('カフェ読書', {}).get('number', 0)}\n"
        response += f"📚 寝る前読書: {props.get('寝る前読書', {}).get('number', 0)}\n\n"
        response += f"<{weekly_page.get('url')}|Notionで開く>"

        say(response)
    except Exception as e:
        logger.error(f"Error checking progress: {e}", exc_info=True)
        say(f"❌ 進捗の取得に失敗しました: {str(e)}")


@slack_app.message(re.compile(r'^タスク$|未完了'))
def handle_task_check(message, say):
    """Check incomplete tasks"""
    try:
        tasks = notion_service.get_incomplete_tasks()[:10]

        if not tasks:
            say("🎉 未完了タスクはありません！")
            return

        response = f"📝 *未完了タスク* (上位{len(tasks)}件)\n\n"

        for i, task in enumerate(tasks, 1):
            props = task.get('properties', {})

            title_prop = props.get('タスク名', {}).get('title', [])
            title = title_prop[0].get('plain_text', '') if title_prop else 'Untitled'

            category_prop = props.get('カテゴリー', {}).get('select')
            category = category_prop.get('name', '') if category_prop else ''

            deadline_prop = props.get('期限', {}).get('date')
            deadline = deadline_prop.get('start', '') if deadline_prop else ''

            response += f"{i}. *{title}*\n"
            if category:
                response += f"   カテゴリー: {category}\n"
            if deadline:
                response += f"   期限: {deadline}\n"
            response += f"   <{task.get('url')}|Notionで開く>\n\n"

        say(response)
    except Exception as e:
        logger.error(f"Error checking tasks: {e}", exc_info=True)
        say(f"❌ タスクの取得に失敗しました: {str(e)}")


@slack_app.message(re.compile(r'(ジム|プロテイン|バナナ|HP|転職|紹介|カフェ|読書)\s*\+?\s*\d+'))
def handle_progress_update(message, say):
    """Update weekly progress"""
    try:
        text = message['text']
        updates = parse_progress_update(text)

        if not updates:
            say("❌ 進捗の更新形式が不正です。例: `ジム 2` または `プロテイン朝 1`")
            return

        # Get current week
        today = date.today()
        week_id = today.strftime('%Y-W%V')

        year, week = week_id.split('-W')
        year = int(year)
        week_num = int(week)

        jan_1 = date(year, 1, 1)
        days_to_monday = (7 - jan_1.weekday()) % 7
        if days_to_monday == 0 and jan_1.weekday() != 0:
            days_to_monday = 7
        first_monday = jan_1 + timedelta(days=days_to_monday)
        start_date = first_monday + timedelta(weeks=week_num - 1)
        end_date = start_date + timedelta(days=6)

        weekly_page = notion_service.get_or_create_weekly_tracker(
            week_id, start_date, end_date
        )
        page_id = weekly_page.get('id')

        # Map updates
        property_mapping = {
            'gym_count': 'ジム回数',
            'protein_morning': 'プロテイン朝',
            'protein_night': 'プロテイン夜',
            'morning_banana': '朝バナナ',
            'hp_cases': 'HP案件獲得',
            'job_placements': '転職成立',
            'referrals': 'いおり紹介',
            'cafe_reading': 'カフェ読書',
            'bedtime_reading': '寝る前読書'
        }

        notion_updates = {}
        for key, value in updates.items():
            if key in property_mapping:
                notion_updates[property_mapping[key]] = value

        notion_service.update_weekly_progress(page_id, notion_updates)

        response = "✅ 進捗を更新しました！\n\n"
        for key, value in updates.items():
            label = property_mapping.get(key, key)
            response += f"{label}: {value}\n"

        say(response)
    except Exception as e:
        logger.error(f"Error updating progress: {e}", exc_info=True)
        say(f"❌ 進捗の更新に失敗しました: {str(e)}")


@slack_app.message(re.compile(r'タスク(?:追加|作成)'))
def handle_task_creation(message, say):
    """Create a new task"""
    try:
        text = message['text']
        task_data = parse_task_creation(text)

        if not task_data:
            say("❌ タスクの作成形式が不正です。例: `タスク追加 筋トレメニュー作成 筋トレ`")
            return

        result = notion_service.create_task(
            task_name=task_data['task_name'],
            category=task_data['category']
        )

        say(f"✅ タスク「{task_data['task_name']}」を作成しました！\n"
            f"カテゴリー: {task_data['category']}\n"
            f"<{result.get('url')}|Notionで開く>")
    except Exception as e:
        logger.error(f"Error creating task: {e}", exc_info=True)
        say(f"❌ タスクの作成に失敗しました: {str(e)}")


@slack_app.message(re.compile(r'今日のページ|デイリーページ'))
def handle_daily_page_creation(message, say):
    """Create today's daily page"""
    try:
        today = date.today()
        result = page_generator.create_daily_page(today)

        say(f"✅ {today.strftime('%Y-%m-%d')} のタスクページを作成しました！\n"
            f"<{result.get('url')}|Notionで開く>")
    except Exception as e:
        logger.error(f"Error creating daily page: {e}", exc_info=True)
        say(f"❌ デイリーページの作成に失敗しました: {str(e)}")


@slack_app.message(re.compile(r'AI提案|提案'))
def handle_ai_suggestion(message, say):
    """Get AI suggestions"""
    try:
        say("🤖 AI提案を生成しています...")

        today = date.today()
        week_id = today.strftime('%Y-W%V')

        year, week = week_id.split('-W')
        year = int(year)
        week_num = int(week)

        jan_1 = date(year, 1, 1)
        days_to_monday = (7 - jan_1.weekday()) % 7
        if days_to_monday == 0 and jan_1.weekday() != 0:
            days_to_monday = 7
        first_monday = jan_1 + timedelta(days=days_to_monday)
        start_date = first_monday + timedelta(weeks=week_num - 1)
        end_date = start_date + timedelta(days=6)

        weekly_page = notion_service.get_or_create_weekly_tracker(
            week_id, start_date, end_date
        )
        tasks = notion_service.get_incomplete_tasks()[:5]

        suggestions = deepseek_service.generate_daily_suggestions(
            weekly_progress=weekly_page,
            incomplete_tasks=tasks,
            calendar_events=[]
        )

        say(f"🤖 *AI提案*\n\n{suggestions}")
    except Exception as e:
        logger.error(f"Error generating AI suggestion: {e}", exc_info=True)
        say(f"❌ AI提案の生成に失敗しました: {str(e)}")


@slack_app.message("")
def handle_default(message, say):
    """Handle unrecognized messages"""
    say("申し訳ありません。コマンドが認識できませんでした。\n"
        "`こんにちは` と送信してヘルプを表示できます。")


# Export handler for Flask integration
handler = SlackRequestHandler(slack_app)


if __name__ == '__main__':
    # Run in Socket Mode for development
    from slack_bolt.adapter.socket_mode import SocketModeHandler

    socket_token = os.environ.get("SLACK_APP_TOKEN")
    if not socket_token:
        logger.error("SLACK_APP_TOKEN is not set")
        sys.exit(1)

    handler = SocketModeHandler(slack_app, socket_token)
    logger.info("Starting Slack bot in Socket Mode")
    handler.start()
