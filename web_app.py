#!/usr/bin/env python3
"""
Web Application for Hyuma's Weekly Tracker
Provides a browser-based GUI for task management and Notion integration.
"""

import os
import sys
from datetime import datetime, date
from flask import Flask, jsonify, request, render_template, send_from_directory
from flask_cors import CORS
import logging
from typing import Dict, Any

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.config import Config
from src.notion_client import NotionService
from src.deepseek_client import DeepSeekService
from src.daily_page_generator import DailyPageGenerator

# Initialize Flask app
app = Flask(__name__,
            static_folder='static',
            template_folder='templates')
CORS(app)  # Enable CORS for all routes

# Initialize logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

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

    logger.info("Web application initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize services: {e}")
    sys.exit(1)


@app.route('/')
def index():
    """Serve the main HTML page"""
    return render_template('index.html')


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/create-daily-page', methods=['POST'])
def create_daily_page():
    """
    Create today's daily page in Notion
    Request body: { "date": "YYYY-MM-DD" } (optional, defaults to today)
    """
    try:
        data = request.get_json() or {}
        date_str = data.get('date')

        if date_str:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        else:
            target_date = date.today()

        logger.info(f"Creating daily page for {target_date}")
        result = page_generator.create_daily_page(target_date)

        return jsonify({
            'success': True,
            'message': f'Daily page created for {target_date}',
            'data': {
                'date': target_date.isoformat(),
                'page_id': result.get('id'),
                'url': result.get('url')
            }
        })
    except Exception as e:
        logger.error(f"Error creating daily page: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/weekly-progress', methods=['GET'])
def get_weekly_progress():
    """
    Get weekly progress for current or specified week
    Query params: week_id (optional, format: YYYY-WWW)
    """
    try:
        week_id = request.args.get('week_id')

        if not week_id:
            # Calculate current week
            today = date.today()
            week_id = today.strftime('%Y-W%V')

        logger.info(f"Fetching weekly progress for {week_id}")

        # Parse week_id to get start and end dates
        year, week = week_id.split('-W')
        year = int(year)
        week_num = int(week)

        # Calculate start and end dates
        from datetime import timedelta
        jan_1 = date(year, 1, 1)
        days_to_monday = (7 - jan_1.weekday()) % 7
        if days_to_monday == 0 and jan_1.weekday() != 0:
            days_to_monday = 7
        first_monday = jan_1 + timedelta(days=days_to_monday)
        start_date = first_monday + timedelta(weeks=week_num - 1)
        end_date = start_date + timedelta(days=6)

        # Get or create weekly tracker
        weekly_page = notion_service.get_or_create_weekly_tracker(
            week_id, start_date, end_date
        )

        # Extract progress data
        props = weekly_page.get('properties', {})
        progress_data = {
            'week_id': week_id,
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'gym_count': props.get('ジム回数', {}).get('number', 0),
            'protein_morning': props.get('プロテイン朝', {}).get('number', 0),
            'protein_night': props.get('プロテイン夜', {}).get('number', 0),
            'morning_banana': props.get('朝バナナ', {}).get('number', 0),
            'hp_cases': props.get('HP案件獲得', {}).get('number', 0),
            'job_placements': props.get('転職成立', {}).get('number', 0),
            'referrals': props.get('いおり紹介', {}).get('number', 0),
            'cafe_reading': props.get('カフェ読書', {}).get('number', 0),
            'bedtime_reading': props.get('寝る前読書', {}).get('number', 0),
            'page_url': weekly_page.get('url')
        }

        return jsonify({
            'success': True,
            'data': progress_data
        })
    except Exception as e:
        logger.error(f"Error fetching weekly progress: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/incomplete-tasks', methods=['GET'])
def get_incomplete_tasks():
    """Get list of incomplete tasks"""
    try:
        logger.info("Fetching incomplete tasks")
        tasks = notion_service.get_incomplete_tasks()

        # Format tasks for frontend
        formatted_tasks = []
        for task in tasks:
            props = task.get('properties', {})

            # Extract title
            title_prop = props.get('タスク名', {}).get('title', [])
            title = title_prop[0].get('plain_text', '') if title_prop else 'Untitled'

            # Extract other properties
            category_prop = props.get('カテゴリー', {}).get('select')
            category = category_prop.get('name', '') if category_prop else ''

            status_prop = props.get('ステータス', {}).get('status')
            status = status_prop.get('name', '') if status_prop else ''

            priority_prop = props.get('優先度', {}).get('select')
            priority = priority_prop.get('name', '') if priority_prop else ''

            deadline_prop = props.get('期限', {}).get('date')
            deadline = deadline_prop.get('start', '') if deadline_prop else ''

            estimated_hours = props.get('見積時間（時間）', {}).get('number', 0)

            formatted_tasks.append({
                'id': task.get('id'),
                'title': title,
                'category': category,
                'status': status,
                'priority': priority,
                'deadline': deadline,
                'estimated_hours': estimated_hours,
                'url': task.get('url')
            })

        return jsonify({
            'success': True,
            'data': formatted_tasks
        })
    except Exception as e:
        logger.error(f"Error fetching incomplete tasks: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/create-task', methods=['POST'])
def create_task():
    """
    Create a new task
    Request body: {
        "task_name": str,
        "category": str,
        "estimated_hours": float (optional),
        "deadline": str (optional, YYYY-MM-DD),
        "priority": str (optional)
    }
    """
    try:
        data = request.get_json()

        task_name = data.get('task_name')
        category = data.get('category')
        estimated_hours = data.get('estimated_hours')
        deadline = data.get('deadline')
        priority = data.get('priority')

        if not task_name or not category:
            return jsonify({
                'success': False,
                'error': 'task_name and category are required'
            }), 400

        logger.info(f"Creating task: {task_name}")
        result = notion_service.create_task(
            task_name=task_name,
            category=category,
            estimated_hours=estimated_hours,
            deadline=deadline,
            priority=priority
        )

        return jsonify({
            'success': True,
            'message': 'Task created successfully',
            'data': {
                'page_id': result.get('id'),
                'url': result.get('url')
            }
        })
    except Exception as e:
        logger.error(f"Error creating task: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/ai-suggestion', methods=['GET'])
def get_ai_suggestion():
    """Get AI-powered daily suggestions"""
    try:
        logger.info("Generating AI suggestions")

        # Get current week info
        today = date.today()
        week_id = today.strftime('%Y-W%V')

        # Get weekly progress
        year, week = week_id.split('-W')
        year = int(year)
        week_num = int(week)

        from datetime import timedelta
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

        # Get incomplete tasks
        tasks = notion_service.get_incomplete_tasks()[:5]  # Top 5

        # Generate AI suggestions
        suggestions = deepseek_service.generate_daily_suggestions(
            weekly_progress=weekly_page,
            incomplete_tasks=tasks,
            calendar_events=[]  # Phase 2
        )

        return jsonify({
            'success': True,
            'data': {
                'suggestions': suggestions,
                'generated_at': datetime.now().isoformat()
            }
        })
    except Exception as e:
        logger.error(f"Error generating AI suggestions: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/update-weekly-progress', methods=['POST'])
def update_weekly_progress():
    """
    Update weekly progress
    Request body: {
        "week_id": str (optional),
        "updates": {
            "gym_count": int,
            "protein_morning": int,
            ...
        }
    }
    """
    try:
        data = request.get_json()
        week_id = data.get('week_id')
        updates = data.get('updates', {})

        if not week_id:
            today = date.today()
            week_id = today.strftime('%Y-W%V')

        # Parse week_id
        year, week = week_id.split('-W')
        year = int(year)
        week_num = int(week)

        from datetime import timedelta
        jan_1 = date(year, 1, 1)
        days_to_monday = (7 - jan_1.weekday()) % 7
        if days_to_monday == 0 and jan_1.weekday() != 0:
            days_to_monday = 7
        first_monday = jan_1 + timedelta(days=days_to_monday)
        start_date = first_monday + timedelta(weeks=week_num - 1)
        end_date = start_date + timedelta(days=6)

        # Get weekly page
        weekly_page = notion_service.get_or_create_weekly_tracker(
            week_id, start_date, end_date
        )
        page_id = weekly_page.get('id')

        # Map frontend field names to Notion property names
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

        # Convert updates to Notion format
        notion_updates = {}
        for key, value in updates.items():
            if key in property_mapping:
                notion_updates[property_mapping[key]] = value

        logger.info(f"Updating weekly progress for {week_id}")
        notion_service.update_weekly_progress(page_id, notion_updates)

        return jsonify({
            'success': True,
            'message': 'Weekly progress updated successfully'
        })
    except Exception as e:
        logger.error(f"Error updating weekly progress: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/slack/events', methods=['POST'])
def slack_events():
    """
    Handle Slack events using Slack Bolt
    """
    try:
        # Import Slack bot handler
        from slack_bot import handler

        return handler.handle(request)
    except ImportError:
        # Fallback if Slack bot is not configured
        logger.warning("Slack bot not configured, using simple handler")

        data = request.get_json()

        # Slack URL verification challenge
        if data.get('type') == 'url_verification':
            return jsonify({'challenge': data.get('challenge')})

        # Simple response
        return jsonify({
            'success': True,
            'message': 'Slack integration available. Configure SLACK_BOT_TOKEN and SLACK_SIGNING_SECRET to enable full features.'
        })
    except Exception as e:
        logger.error(f"Error processing Slack event: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'

    logger.info(f"Starting web server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=debug)
