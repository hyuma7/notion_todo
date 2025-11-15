#!/usr/bin/env python3
"""
MCP (Model Context Protocol) サーバー

このサーバーは、Hyuma's Weekly Tracker システムへのMCPインターフェースを提供します。
Claude DesktopやCLIからこのシステムの機能を呼び出すことができます。
"""

import asyncio
import logging
from datetime import datetime, date
from typing import Any, Sequence

from mcp.server import Server
from mcp.types import (
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
)
from mcp.server.stdio import stdio_server

from src.config import config
from src.daily_page_generator import daily_page_generator
from src.notion_client import notion_service
from src.deepseek_client import deepseek_service

# ログ設定
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# MCPサーバーの初期化
app = Server("hyuma-weekly-tracker")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """
    利用可能なツールのリストを返す
    """
    return [
        Tool(
            name="create_daily_page",
            description=(
                "指定された日付の日次タスクページをNotionに作成します。"
                "日付を指定しない場合は、今日のページを作成します。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {
                        "type": "string",
                        "description": "対象日付 (YYYY-MM-DD形式、省略可能)",
                        "pattern": r"^\d{4}-\d{2}-\d{2}$"
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="get_weekly_progress",
            description=(
                "指定された週IDの週次進捗状況を取得します。"
                "週IDは YYYY-WWW 形式（例: 2025-W47）で指定します。"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "week_id": {
                        "type": "string",
                        "description": "週ID (YYYY-WWW形式)",
                        "pattern": r"^\d{4}-W\d{2}$"
                    }
                },
                "required": ["week_id"]
            }
        ),
        Tool(
            name="get_incomplete_tasks",
            description="未完了のタスク一覧を取得します。",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="create_task",
            description="新しいタスクをタスクマスタDBに作成します。",
            inputSchema={
                "type": "object",
                "properties": {
                    "task_name": {
                        "type": "string",
                        "description": "タスク名"
                    },
                    "category": {
                        "type": "string",
                        "description": "カテゴリ",
                        "enum": ["筋トレ", "金稼ぎ", "読書", "その他"]
                    },
                    "estimated_hours": {
                        "type": "number",
                        "description": "予定工数（時間）"
                    },
                    "deadline": {
                        "type": "string",
                        "description": "期限 (YYYY-MM-DD形式、省略可能)",
                        "pattern": r"^\d{4}-\d{2}-\d{2}$"
                    },
                    "priority": {
                        "type": "string",
                        "description": "優先度",
                        "enum": ["高", "中", "低"],
                        "default": "中"
                    }
                },
                "required": ["task_name", "category"]
            }
        ),
        Tool(
            name="get_ai_suggestion",
            description=(
                "現在の週次進捗と未完了タスクを基に、"
                "DeepSeek AIから今日の優先タスクの提案を取得します。"
            ),
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="update_weekly_progress",
            description=(
                "週次トラッカーの進捗を更新します。"
                "例: ジム回数、プロテイン朝、カフェ読書など"
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "week_id": {
                        "type": "string",
                        "description": "週ID (YYYY-WWW形式)",
                        "pattern": r"^\d{4}-W\d{2}$"
                    },
                    "updates": {
                        "type": "object",
                        "description": "更新する項目と値 (例: {\"ジム回数\": 1})",
                        "additionalProperties": {"type": "number"}
                    }
                },
                "required": ["week_id", "updates"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
    """
    ツールを実行
    """
    try:
        if name == "create_daily_page":
            # 日次ページ作成
            target_date = None
            if arguments.get("date"):
                target_date = datetime.strptime(arguments["date"], "%Y-%m-%d").date()

            result = daily_page_generator.generate_daily_page(target_date)

            if result["status"] == "created":
                return [
                    TextContent(
                        type="text",
                        text=(
                            f"✅ 日次ページを作成しました\n\n"
                            f"日付: {result['date']}\n"
                            f"週ID: {result['week_id']}\n"
                            f"ページURL: {result['url']}"
                        )
                    )
                ]
            elif result["status"] == "already_exists":
                return [
                    TextContent(
                        type="text",
                        text=f"⚠️ 日次ページは既に存在します (ページID: {result['page_id']})"
                    )
                ]

        elif name == "get_weekly_progress":
            # 週次進捗取得
            week_id = arguments["week_id"]

            # 週の開始日・終了日を計算（簡易版）
            year, week = week_id.split("-W")
            # ISO週番号から日付を計算
            from datetime import datetime, timedelta
            jan4 = datetime(int(year), 1, 4)
            week_start = jan4 - timedelta(days=jan4.weekday()) + timedelta(weeks=int(week) - 1)
            week_end = week_start + timedelta(days=6)

            tracker = notion_service.get_or_create_weekly_tracker(
                week_id,
                week_start.date(),
                week_end.date()
            )

            progress_text = f"📊 週次進捗: {week_id}\n\n"
            progress_text += "### 筋トレ\n"
            progress_text += f"- ジム: {tracker['properties'].get('ジム回数', {}).get('number', 0)}/2回\n"
            progress_text += f"- プロテイン朝: {tracker['properties'].get('プロテイン朝', {}).get('number', 0)}/7回\n"
            progress_text += f"- プロテイン夜: {tracker['properties'].get('プロテイン夜', {}).get('number', 0)}/7回\n"
            progress_text += f"- 朝バナナ: {tracker['properties'].get('朝バナナ', {}).get('number', 0)}/7回\n\n"

            progress_text += "### 金稼ぎ\n"
            progress_text += f"- HP案件獲得: {tracker['properties'].get('HP案件獲得', {}).get('number', 0)}/3件\n"
            progress_text += f"- 転職成立: {tracker['properties'].get('転職成立', {}).get('number', 0)}/3件\n"
            progress_text += f"- いおり紹介: {tracker['properties'].get('いおり紹介', {}).get('number', 0)}/5人\n"
            progress_text += f"- オフ会参加: {tracker['properties'].get('オフ会参加', {}).get('number', 0)}/4回\n\n"

            progress_text += "### 読書\n"
            progress_text += f"- カフェ読書: {tracker['properties'].get('カフェ読書', {}).get('number', 0)}/2回\n"
            progress_text += f"- 寝る前読書: {tracker['properties'].get('寝る前読書', {}).get('number', 0)}/7回\n"

            return [TextContent(type="text", text=progress_text)]

        elif name == "get_incomplete_tasks":
            # 未完了タスク取得
            tasks = notion_service.get_incomplete_tasks()

            if not tasks:
                return [TextContent(type="text", text="✅ 未完了タスクはありません")]

            tasks_text = f"📝 未完了タスク ({len(tasks)}件)\n\n"
            for i, task in enumerate(tasks[:10], 1):  # 上位10件
                task_name = deepseek_service._extract_title(task)
                deadline = deepseek_service._extract_date(task, "期限")
                status_prop = task["properties"].get("ステータス", {})
                status = status_prop.get("select", {}).get("name", "不明")

                tasks_text += f"{i}. [{status}] {task_name}"
                if deadline:
                    tasks_text += f" (期限: {deadline})"
                tasks_text += "\n"

            return [TextContent(type="text", text=tasks_text)]

        elif name == "create_task":
            # タスク作成
            task_name = arguments["task_name"]
            category = arguments["category"]
            estimated_hours = arguments.get("estimated_hours")
            deadline_str = arguments.get("deadline")
            priority = arguments.get("priority", "中")

            deadline = None
            if deadline_str:
                deadline = datetime.strptime(deadline_str, "%Y-%m-%d").date()

            task = notion_service.create_task(
                task_name=task_name,
                category=category,
                estimated_hours=estimated_hours,
                deadline=deadline,
                priority=priority
            )

            return [
                TextContent(
                    type="text",
                    text=f"✅ タスクを作成しました: {task_name} ({category}, 優先度: {priority})"
                )
            ]

        elif name == "get_ai_suggestion":
            # AI提案取得
            # 今週の週次トラッカーを取得
            today = datetime.now(config.get_timezone()).date()
            iso_year, iso_week, _ = today.isocalendar()
            week_id = f"{iso_year}-W{iso_week:02d}"

            from datetime import timedelta
            week_start = today - timedelta(days=today.weekday())
            week_end = week_start + timedelta(days=6)

            tracker = notion_service.get_or_create_weekly_tracker(
                week_id, week_start, week_end
            )

            # 進捗データ抽出
            weekly_progress = {}
            properties = tracker.get("properties", {})
            number_props = [
                "ジム回数", "プロテイン朝", "プロテイン夜", "朝バナナ",
                "HP案件獲得", "転職成立", "いおり紹介", "オフ会参加",
                "カフェ読書", "寝る前読書"
            ]
            for prop_name in number_props:
                prop = properties.get(prop_name, {})
                if prop.get("type") == "number":
                    weekly_progress[prop_name] = prop.get("number", 0) or 0

            # 未完了タスク取得
            incomplete_tasks = notion_service.get_incomplete_tasks()

            # AI提案生成
            suggestion = deepseek_service.generate_daily_suggestions(
                weekly_progress,
                incomplete_tasks,
                []  # カレンダー予定はPhase 2
            )

            return [
                TextContent(
                    type="text",
                    text=f"🤖 AI提案\n\n{suggestion}"
                )
            ]

        elif name == "update_weekly_progress":
            # 週次進捗更新
            week_id = arguments["week_id"]
            updates = arguments["updates"]

            # 週次トラッカーを取得
            year, week = week_id.split("-W")
            from datetime import datetime, timedelta
            jan4 = datetime(int(year), 1, 4)
            week_start = jan4 - timedelta(days=jan4.weekday()) + timedelta(weeks=int(week) - 1)
            week_end = week_start + timedelta(days=6)

            tracker = notion_service.get_or_create_weekly_tracker(
                week_id, week_start.date(), week_end.date()
            )

            # 進捗更新
            notion_service.update_weekly_progress(tracker["id"], updates)

            update_text = ", ".join([f"{k}: {v}" for k, v in updates.items()])
            return [
                TextContent(
                    type="text",
                    text=f"✅ 週次進捗を更新しました ({week_id})\n{update_text}"
                )
            ]

        else:
            return [TextContent(type="text", text=f"❌ 不明なツール: {name}")]

    except Exception as e:
        logger.exception(f"ツール実行エラー: {name}")
        return [TextContent(type="text", text=f"❌ エラー: {str(e)}")]


async def main():
    """MCPサーバーを起動"""
    # 環境変数の検証
    is_valid, errors = config.validate()
    if not is_valid:
        logger.error("環境変数の検証に失敗しました:")
        for error in errors:
            logger.error(f"  - {error}")
        return

    logger.info("Hyuma's Weekly Tracker MCP サーバーを起動します...")

    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
