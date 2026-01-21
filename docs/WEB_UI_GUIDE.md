# Web UI使用ガイド

Hyuma's Weekly Trackerのブラウザベースのグラフィカルインターフェースの使用方法を説明します。

## 目次

1. [セットアップ](#セットアップ)
2. [Web UIの起動](#web-uiの起動)
3. [機能説明](#機能説明)
4. [Slack統合](#slack統合)
5. [トラブルシューティング](#トラブルシューティング)

---

## セットアップ

### 1. 依存パッケージのインストール

```bash
pip install -r requirements.txt
```

### 2. 環境変数の設定

`.env`ファイルに以下の環境変数を設定してください。

```bash
# 必須: Notion API設定
NOTION_API_KEY=secret_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
NOTION_GOAL_MASTER_DB_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
NOTION_WEEKLY_TRACKER_DB_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
NOTION_DAILY_TASK_DB_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
NOTION_TASK_MASTER_DB_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# 必須: DeepSeek API設定
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
DEEPSEEK_API_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-chat

# オプション: Web UI設定
PORT=5000
FLASK_DEBUG=False

# オプション: Slack統合（Slackからの予定変更機能を使う場合）
SLACK_BOT_TOKEN=xoxb-xxxxxxxxxxxxxxxxxxxxxxxxxx
SLACK_SIGNING_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
SLACK_APP_TOKEN=xapp-xxxxxxxxxxxxxxxxxxxxxxxxxx
```

---

## Web UIの起動

### 開発環境での起動

```bash
python web_app.py
```

デフォルトで `http://localhost:5000` でアクセスできます。

### 本番環境での起動（Gunicorn使用）

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 web_app:app
```

---

## 機能説明

### 1. 今日のタスク生成

![今日のタスク生成](images/daily-task-generation.png)

**「✨ 今日のタスクページを生成」**ボタンをクリックすると：

- 今日の日付でNotionにデイリータスクページが自動生成されます
- 今週の進捗状況が含まれます
- 未完了タスクのリストが含まれます
- AIによる今日の提案が含まれます

**使い方：**
1. ボタンをクリック
2. 数秒待つと「✅ YYYY-MM-DD のタスクページを作成しました！」と表示
3. 表示されたURLからNotionページにアクセス可能

### 2. AI提案の取得

**「🤖 AI提案を取得」**ボタンをクリックすると：

- 今週の進捗状況を分析
- 未完了タスクを確認
- DeepSeek AIが今日やるべきことを3-5項目提案

**提案内容の例：**
```
1. 筋トレ: 今週ジムに2回行っていますね！あと1回行けば目標達成です。
2. プロテイン摂取を忘れずに。朝と夜の両方を心がけましょう。
3. 転職案件の進捗確認: 今週まだ0件なので、優先度高のタスクから取り組みましょう。
4. カフェ読書: リフレッシュも兼ねて、今日30分読書時間を確保してみては？
5. 期限が近いタスク「〇〇」を優先的に対応しましょう。
```

### 3. 今週の進捗確認

**自動表示される情報：**

- **週ID**: 現在の週番号（例: 2026-W03）
- **期間**: 今週の月曜日〜日曜日
- **進捗メトリクス**:
  - 🏋️ ジム回数
  - 🥛 プロテイン朝/夜
  - 🍌 朝バナナ
  - 💼 HP案件獲得
  - 🎯 転職成立
  - 🤝 いおり紹介
  - ☕ カフェ読書
  - 📚 寝る前読書

**進捗の更新：**

1. 各項目の数値を入力
2. 「💾 進捗を保存」ボタンをクリック
3. Notionの週次トラッカーページに即座に反映されます

**「🔄 更新」ボタン：** 最新の進捗データをNotionから再取得します。

### 4. 未完了タスク一覧

**表示される情報：**

- タスク名（クリックでNotionページに移動）
- カテゴリー（筋トレ/金稼ぎ/読書/その他）
- ステータス（▲未着手/△進行中）
- 優先度（高/中/低）
- 期限
- 見積時間

**使い方：**

- 「🔄 更新」ボタンで最新のタスクリストを取得
- タスク名をクリックしてNotionで詳細を確認・編集

### 5. 新しいタスクの作成

**フォーム入力項目：**

- **タスク名*** (必須): 例「筋トレメニューを作成」
- **カテゴリー*** (必須): 筋トレ/金稼ぎ/読書/その他
- **見積時間（時間）**: 例「2.5」
- **期限**: カレンダーから選択
- **優先度**: 高/中/低

**使い方：**

1. フォームに必要事項を入力
2. 「✅ タスクを作成」ボタンをクリック
3. NotionのTask Master DBに新しいタスクが作成されます
4. 未完了タスク一覧に自動的に反映されます

---

## Slack統合

Slackからタスク管理や進捗更新ができる機能です。

### セットアップ

#### 1. Slack Appの作成

1. [Slack API](https://api.slack.com/apps)にアクセス
2. 「Create New App」→「From scratch」
3. App名を入力（例: Hyuma's Weekly Tracker）
4. ワークスペースを選択

#### 2. Bot Tokenの取得

1. 「OAuth & Permissions」に移動
2. **Bot Token Scopes**に以下を追加:
   - `app_mentions:read`
   - `chat:write`
   - `channels:history`
   - `im:history`
   - `im:read`
   - `im:write`
3. 「Install to Workspace」をクリック
4. **Bot User OAuth Token** (`xoxb-...`)をコピー → `.env`の`SLACK_BOT_TOKEN`に設定

#### 3. Signing Secretの取得

1. 「Basic Information」に移動
2. **Signing Secret**をコピー → `.env`の`SLACK_SIGNING_SECRET`に設定

#### 4. App-Level Tokenの取得（Socket Mode使用時）

1. 「Basic Information」→「App-Level Tokens」
2. 「Generate Token and Scopes」をクリック
3. Scopeに`connections:write`を追加
4. トークン (`xapp-...`)をコピー → `.env`の`SLACK_APP_TOKEN`に設定

#### 5. Event Subscriptionsの設定（HTTP Mode使用時）

1. 「Event Subscriptions」に移動
2. 「Enable Events」をON
3. **Request URL**に以下を設定:
   ```
   https://your-domain.com/api/slack/events
   ```
4. **Subscribe to bot events**に以下を追加:
   - `message.im`
   - `app_mention`

### Slackコマンド一覧

Slackでボットにメンションまたはダイレクトメッセージで以下のコマンドを送信できます。

| コマンド | 説明 | 例 |
|---------|------|-----|
| `こんにちは` | ヘルプメッセージを表示 | `こんにちは` |
| `進捗` | 今週の進捗を確認 | `進捗` |
| `タスク` | 未完了タスク一覧を表示 | `タスク` |
| `ジム 2` | 進捗を更新（ジムに2回行った） | `ジム 3` |
| `プロテイン朝 5` | プロテイン朝の回数を更新 | `プロテイン朝 5` |
| `HP 2` | HP案件獲得数を更新 | `HP案件 2` |
| `転職 1` | 転職成立数を更新 | `転職成立 1` |
| `カフェ 3` | カフェ読書の回数を更新 | `カフェ読書 3` |
| `タスク追加 [タスク名]` | 新しいタスクを作成 | `タスク追加 筋トレメニュー作成 筋トレ` |
| `今日のページ` | 今日のタスクページを生成 | `今日のページ` |
| `AI提案` | AIによる提案を取得 | `AI提案` |

### Slackからの進捗更新例

```
ユーザー: ジム 3
ボット: ✅ 進捗を更新しました！
       ジム回数: 3

ユーザー: プロテイン朝 5
ボット: ✅ 進捗を更新しました！
       プロテイン朝: 5

ユーザー: タスク追加 読書会の準備 読書
ボット: ✅ タスク「読書会の準備」を作成しました！
       カテゴリー: 読書
       <Notionリンク>
```

### Slack Botの起動方法

#### Socket Mode（開発環境推奨）

```bash
python slack_bot.py
```

#### HTTP Mode（本番環境推奨）

Web UIと統合されているため、`web_app.py`を起動するだけでOK:

```bash
python web_app.py
```

または

```bash
gunicorn -w 4 -b 0.0.0.0:5000 web_app:app
```

---

## APIエンドポイント

Web UIは以下のREST APIエンドポイントを提供します。

### 1. ヘルスチェック

```http
GET /api/health
```

**レスポンス:**
```json
{
  "status": "healthy",
  "timestamp": "2026-01-21T10:30:00"
}
```

### 2. デイリーページ作成

```http
POST /api/create-daily-page
Content-Type: application/json

{
  "date": "2026-01-21"  // オプション（省略時は今日）
}
```

**レスポンス:**
```json
{
  "success": true,
  "message": "Daily page created for 2026-01-21",
  "data": {
    "date": "2026-01-21",
    "page_id": "xxxxx",
    "url": "https://notion.so/..."
  }
}
```

### 3. 週次進捗取得

```http
GET /api/weekly-progress?week_id=2026-W03
```

**レスポンス:**
```json
{
  "success": true,
  "data": {
    "week_id": "2026-W03",
    "start_date": "2026-01-13",
    "end_date": "2026-01-19",
    "gym_count": 3,
    "protein_morning": 5,
    "protein_night": 4,
    "morning_banana": 6,
    "hp_cases": 2,
    "job_placements": 1,
    "referrals": 0,
    "cafe_reading": 2,
    "bedtime_reading": 4,
    "page_url": "https://notion.so/..."
  }
}
```

### 4. 未完了タスク取得

```http
GET /api/incomplete-tasks
```

**レスポンス:**
```json
{
  "success": true,
  "data": [
    {
      "id": "xxxxx",
      "title": "筋トレメニューを作成",
      "category": "筋トレ",
      "status": "▲未着手",
      "priority": "高",
      "deadline": "2026-01-25",
      "estimated_hours": 2.5,
      "url": "https://notion.so/..."
    }
  ]
}
```

### 5. タスク作成

```http
POST /api/create-task
Content-Type: application/json

{
  "task_name": "筋トレメニューを作成",
  "category": "筋トレ",
  "estimated_hours": 2.5,
  "deadline": "2026-01-25",
  "priority": "高"
}
```

**レスポンス:**
```json
{
  "success": true,
  "message": "Task created successfully",
  "data": {
    "page_id": "xxxxx",
    "url": "https://notion.so/..."
  }
}
```

### 6. AI提案取得

```http
GET /api/ai-suggestion
```

**レスポンス:**
```json
{
  "success": true,
  "data": {
    "suggestions": "1. 筋トレ: 今週ジムに2回...\n2. ...",
    "generated_at": "2026-01-21T10:30:00"
  }
}
```

### 7. 週次進捗更新

```http
POST /api/update-weekly-progress
Content-Type: application/json

{
  "week_id": "2026-W03",  // オプション（省略時は今週）
  "updates": {
    "gym_count": 3,
    "protein_morning": 5,
    "hp_cases": 2
  }
}
```

**レスポンス:**
```json
{
  "success": true,
  "message": "Weekly progress updated successfully"
}
```

### 8. Slackイベント受信

```http
POST /api/slack/events
Content-Type: application/json

{
  "type": "event_callback",
  "event": {
    "type": "message",
    "text": "ジム 3",
    "user": "U123456",
    "channel": "C123456"
  }
}
```

---

## トラブルシューティング

### Web UIが起動しない

**症状:** `python web_app.py`実行時にエラーが発生

**原因と対処法:**

1. **依存パッケージが不足**
   ```bash
   pip install -r requirements.txt
   ```

2. **環境変数が未設定**
   - `.env`ファイルが存在するか確認
   - 必須の環境変数（`NOTION_API_KEY`など）が設定されているか確認

3. **ポートが既に使用されている**
   ```bash
   # ポート番号を変更
   PORT=8000 python web_app.py
   ```

### 今日のタスクページ生成が失敗する

**症状:** 「❌ エラー: ...」と表示される

**原因と対処法:**

1. **Notion APIキーが無効**
   - Notionで新しいインテグレーションを作成し、APIキーを更新

2. **データベースIDが間違っている**
   - NotionでデータベースのURLを確認
   - URL内の32文字のIDを`.env`に設定

3. **データベースにアクセス権限がない**
   - Notionのデータベースページでインテグレーションを招待

### AI提案が生成されない

**症状:** 「❌ エラー: ...」と表示される

**原因と対処法:**

1. **DeepSeek APIキーが無効**
   - [DeepSeek](https://platform.deepseek.com/)でAPIキーを確認

2. **APIクォータ不足**
   - DeepSeekのダッシュボードで残高を確認

### Slack統合が動作しない

**症状:** Slackからメッセージを送っても反応がない

**原因と対処法:**

1. **環境変数が未設定**
   - `SLACK_BOT_TOKEN`、`SLACK_SIGNING_SECRET`が設定されているか確認

2. **Slack Appの権限不足**
   - Slack Appの「OAuth & Permissions」で必要なスコープが追加されているか確認

3. **Event Subscriptionsの設定ミス**
   - Request URLが正しく設定されているか確認
   - URLが認証済み（チェックマーク付き）か確認

4. **ボットがチャンネルに招待されていない**
   ```
   /invite @HyumasWeeklyTracker
   ```

### 進捗が更新されない

**症状:** 「💾 進捗を保存」をクリックしても変更が反映されない

**原因と対処法:**

1. **ブラウザのキャッシュをクリア**
   - ページをリロード（Ctrl+F5 / Cmd+Shift+R）

2. **Notion側で直接確認**
   - Notionの週次トラッカーページで値が更新されているか確認

3. **同時編集の競合**
   - Notionで他のプロセスが同時に更新していないか確認

---

## 開発者向け情報

### プロジェクト構造

```
notion_todo/
├── web_app.py              # Flask Web UIメインファイル
├── slack_bot.py            # Slack統合ハンドラー
├── templates/
│   └── index.html          # メインHTMLテンプレート
├── static/
│   ├── css/
│   │   └── styles.css      # スタイルシート
│   └── js/
│       └── app.js          # フロントエンドJavaScript
├── src/
│   ├── config.py           # 設定管理
│   ├── notion_client.py    # Notion API クライアント
│   ├── deepseek_client.py  # DeepSeek API クライアント
│   └── daily_page_generator.py  # デイリーページ生成ロジック
├── requirements.txt        # 依存パッケージ
└── .env                    # 環境変数
```

### カスタマイズ

#### CSSのカスタマイズ

`static/css/styles.css`を編集してデザインを変更できます。

#### 新しいAPIエンドポイントの追加

`web_app.py`に新しいルートを追加:

```python
@app.route('/api/your-endpoint', methods=['GET', 'POST'])
def your_function():
    # 処理
    return jsonify({'success': True, 'data': data})
```

#### Slackコマンドの追加

`slack_bot.py`に新しいハンドラーを追加:

```python
@slack_app.message(re.compile(r'あなたのパターン'))
def handle_your_command(message, say):
    # 処理
    say("レスポンス")
```

---

## サポート

問題が解決しない場合は、以下の情報を含めてIssueを作成してください：

- エラーメッセージ全文
- 実行環境（OS、Pythonバージョン）
- `.env`の設定内容（APIキーなどは除く）
- 実行したコマンド

---

## ライセンス

このプロジェクトは個人使用を目的としています。
