# Hyuma's Weekly Tracker with AI

毎朝自動でNotionに日次タスクページを生成し、週次目標の進捗を管理するAI駆動のシステム。DeepSeek APIによる低コストなAI提案機能を搭載。

## 特徴

- 🌐 **Web UI（ブラウザGUI）** - モダンで使いやすいタスク管理インターフェース
- 💬 **Slack統合** - Slackから進捗更新やタスク作成が可能
- ⏰ 毎朝7:00に自動で日次タスクページを生成
- 📊 週次目標（筋トレ/金稼ぎ/読書）の進捗を自動追跡
- 🤖 DeepSeek AIによる優先タスクの提案
- 📅 Googleカレンダー連携（Phase 2で実装予定）
- 🔧 MCP (Model Context Protocol) 対応でClaude Desktopから直接操作可能
- ⚙️ 完全に.envで設定を管理

## 目次

- [システム要件](#システム要件)
- [セットアップ](#セットアップ)
- [使用方法](#使用方法)
- [Web UI（ブラウザGUI）](#web-uiブラウザgui)
- [Slack統合](#slack統合)
- [MCP連携](#mcp連携)
- [開発フェーズ](#開発フェーズ)
- [トラブルシューティング](#トラブルシューティング)

---

## システム要件

- Python 3.11以上
- Notionアカウント
- DeepSeek APIキー
- （オプション）Googleカレンダーアカウント（Phase 2）

---

## セットアップ

### 1. リポジトリのクローン

```bash
git clone https://github.com/hyuma7/notion_todo.git
cd notion_todo
```

### 2. 仮想環境の作成

```bash
python3 -m venv venv
source venv/bin/activate  # Windowsの場合: venv\Scripts\activate
```

### 3. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 4. Notionデータベースの作成

詳細な手順は [docs/database_design.md](docs/database_design.md) を参照してください。

#### 4.1 Notion Integration の作成

1. https://www.notion.so/my-integrations にアクセス
2. 「New integration」をクリック
3. 名前: `Hyuma Weekly Tracker`
4. Associated workspace を選択
5. 「Submit」をクリックしてAPIキーをコピー

#### 4.2 データベースの作成

以下の4つのデータベースをNotionで作成してください：

1. **目標マスタDB** - 2026年Q1の目標管理
2. **週次トラッカーDB** - 週単位の進捗追跡
3. **日次タスクDB** - 毎日のタスクページ
4. **タスクマスタDB** - すべてのタスク管理

各データベースのプロパティ定義は [docs/database_design.md](docs/database_design.md) を参照。

#### 4.3 データベースIDの取得

1. 各データベースページを開く
2. URLをコピー（例: `https://notion.so/xxxxx?v=yyyyy`）
3. `?v=` の前の32文字がデータベースID

#### 4.4 Integrationの接続

各データベースページで：
1. 右上の「...」メニューをクリック
2. 「接続」→「Hyuma Weekly Tracker」を選択

### 5. DeepSeek APIキーの取得

1. https://platform.deepseek.com にアクセス
2. アカウント登録/ログイン
3. APIキーを作成してコピー

### 6. 環境変数の設定

`.env.example` をコピーして `.env` ファイルを作成：

```bash
cp .env.example .env
```

`.env` ファイルを編集して、取得した情報を設定：

```bash
# Notion API設定
NOTION_API_KEY=secret_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
NOTION_GOAL_MASTER_DB_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
NOTION_WEEKLY_TRACKER_DB_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
NOTION_DAILY_TASK_DB_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
NOTION_TASK_MASTER_DB_ID=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx

# DeepSeek API設定
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
DEEPSEEK_API_BASE_URL=https://api.deepseek.com/v1
DEEPSEEK_MODEL=deepseek-chat

# タイムゾーン設定
TIMEZONE=Asia/Tokyo

# デイリーページ生成時刻（24時間形式）
DAILY_PAGE_HOUR=7
DAILY_PAGE_MINUTE=0

# ログレベル
LOG_LEVEL=INFO
```

### 7. 初期データの投入

目標マスタDBに、2026年Q1の目標を手動で登録してください。

例：
- ベンチプレス90kg達成
- レッグプレス158kg×10×4
- 懸垂25回連続
- HP案件3件獲得
- 転職者3件成立
- いおり紹介5人
- 健康本読了
- 佐藤の世界史読了
- 地政学本読了

---

## 使用方法

### 日次ページの手動生成

今日のページを生成：

```bash
python scripts/create_daily_page.py
```

特定の日付のページを生成：

```bash
python scripts/create_daily_page.py 2025-11-18
```

### 自動実行（cron設定）

毎朝7:00に自動実行する場合（Linux/Mac）：

```bash
crontab -e
```

以下を追加：

```cron
0 7 * * * cd /path/to/notion_todo && /path/to/venv/bin/python scripts/create_daily_page.py >> /tmp/daily_page.log 2>&1
```

---

## Web UI（ブラウザGUI）

ブラウザから直感的にタスク管理ができるWebインターフェースが利用できます。

### Web UIの起動

```bash
python web_app.py
```

ブラウザで `http://localhost:5000` にアクセスしてください。

### 主な機能

#### 1. 今日のタスク生成
- **✨ 今日のタスクページを生成**ボタンをクリック
- Notionに今日のタスクページが自動生成されます
- AI提案、進捗状況、未完了タスクが含まれます

#### 2. 週次進捗確認・更新
- 今週の進捗が自動的に表示されます
  - ジム回数、プロテイン摂取、読書など9つの指標
- 進捗を更新して**💾 進捗を保存**ボタンで即座にNotionに反映

#### 3. AI提案の取得
- **🤖 AI提案を取得**ボタンをクリック
- DeepSeek AIが今日やるべきことを提案
- 週次進捗と未完了タスクを分析した結果

#### 4. 未完了タスク一覧
- 自動的に未完了タスクを表示
- カテゴリー、優先度、期限でフィルタリング
- タスク名をクリックするとNotionページに移動

#### 5. 新規タスク作成
- フォームからタスクを作成
- タスク名、カテゴリー、見積時間、期限、優先度を設定

### 本番環境での起動（Gunicorn）

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 web_app:app
```

詳細なWeb UI使用方法は [docs/WEB_UI_GUIDE.md](docs/WEB_UI_GUIDE.md) を参照してください。

---

## Slack統合

Slackからチャットでタスク管理や進捗更新ができます。

### 基本的なセットアップ

1. **Slack Appの作成**
   - [Slack API](https://api.slack.com/apps)で新しいAppを作成

2. **環境変数の設定**
   ```bash
   SLACK_BOT_TOKEN=xoxb-xxxxxxxxxxxxxxxxxxxxxxxxxx
   SLACK_SIGNING_SECRET=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   SLACK_APP_TOKEN=xapp-xxxxxxxxxxxxxxxxxxxxxxxxxx
   ```

3. **Slack Botの起動**
   ```bash
   python slack_bot.py
   ```

   または、Web UIと統合起動：
   ```bash
   python web_app.py
   ```

### Slackコマンド

| コマンド | 説明 | 例 |
|---------|------|-----|
| `こんにちは` | ヘルプを表示 | `こんにちは` |
| `進捗` | 今週の進捗を確認 | `進捗` |
| `タスク` | 未完了タスク一覧 | `タスク` |
| `ジム 3` | ジム回数を更新 | `ジム 3` |
| `プロテイン朝 5` | プロテイン朝を更新 | `プロテイン朝 5` |
| `タスク追加 [名前]` | タスク作成 | `タスク追加 筋トレメニュー作成 筋トレ` |
| `今日のページ` | デイリーページ生成 | `今日のページ` |
| `AI提案` | AI提案を取得 | `AI提案` |

### 使用例

```
ユーザー: ジム 3
ボット: ✅ 進捗を更新しました！
       ジム回数: 3

ユーザー: タスク追加 読書会の準備 読書
ボット: ✅ タスク「読書会の準備」を作成しました！
       カテゴリー: 読書
```

詳細なSlack統合設定は [docs/WEB_UI_GUIDE.md#slack統合](docs/WEB_UI_GUIDE.md#slack統合) を参照してください。

---

## MCP連携

このシステムは Model Context Protocol (MCP) に対応しており、Claude DesktopやCLIから直接操作できます。

### Claude Desktop での設定

`~/.config/claude-desktop/config.json` に以下を追加：

```json
{
  "mcpServers": {
    "hyuma-weekly-tracker": {
      "command": "/path/to/notion_todo/venv/bin/python",
      "args": ["/path/to/notion_todo/mcp_server.py"],
      "env": {
        "PYTHONPATH": "/path/to/notion_todo"
      }
    }
  }
}
```

### 利用可能なMCPツール

1. **create_daily_page** - 日次ページを作成
2. **get_weekly_progress** - 週次進捗を取得
3. **get_incomplete_tasks** - 未完了タスクを取得
4. **create_task** - 新しいタスクを作成
5. **get_ai_suggestion** - AI提案を取得
6. **update_weekly_progress** - 週次進捗を更新

### MCP サーバーの起動（テスト）

```bash
python mcp_server.py
```

---

## 開発フェーズ

### Phase 1（完了） ✅

- [x] 基本的なNotion自動ページ生成
- [x] DeepSeek API統合・AI提案機能
- [x] 週次進捗管理
- [x] MCP対応
- [x] Web UI（ブラウザGUI）
- [x] Slack統合（チャットから予定変更）

### Phase 2（予定：11/25-12/01）

- [ ] Googleカレンダー連携
- [ ] カレンダー予定の自動取得・表示

### Phase 3（予定：12/02-12/08）

- [ ] AI提案機能の強化
- [ ] 過去データからの学習

### Phase 4（予定：12/09-12/15）

- [ ] 週次レビュー自動生成
- [ ] 達成率の可視化

### Phase 5（予定：12/16-）

- [ ] Google Cloud Functions / AWS Lambda へのデプロイ
- [ ] Cloud Scheduler による自動実行
- [ ] 運用・改善

---

## ファイル構造

```
notion_todo/
├── .env                      # 環境変数（gitignore）
├── .env.example              # 環境変数テンプレート
├── .gitignore
├── requirements.txt          # Python依存関係
├── README.md                 # このファイル
├── web_app.py                # Flask Web UIメインファイル
├── slack_bot.py              # Slack統合ハンドラー
├── mcp_server.py             # MCPサーバー
├── templates/
│   └── index.html            # Web UIテンプレート
├── static/
│   ├── css/
│   │   └── styles.css        # スタイルシート
│   └── js/
│       └── app.js            # フロントエンドJavaScript
├── src/
│   ├── __init__.py
│   ├── config.py             # 環境変数読み込み
│   ├── notion_client.py      # Notion API連携
│   ├── deepseek_client.py    # DeepSeek API連携
│   └── daily_page_generator.py # 日次ページ生成
├── scripts/
│   └── create_daily_page.py  # 実行スクリプト
└── docs/
    ├── database_design.md    # データベース設計ドキュメント
    └── WEB_UI_GUIDE.md       # Web UI使用ガイド
```

---

## トラブルシューティング

### エラー: "NOTION_API_KEY が設定されていません"

`.env` ファイルが正しく作成され、必要な環境変数がすべて設定されているか確認してください。

### エラー: "Notion API エラー"

1. Notion IntegrationのAPIキーが正しいか確認
2. データベースにIntegrationが接続されているか確認
3. データベースIDが正しいか確認（32文字のID）

### エラー: "DeepSeek API エラー"

1. DeepSeek APIキーが有効か確認
2. API使用量制限に達していないか確認
3. インターネット接続を確認

### 日次ページが重複して作成される

既存のページチェック機能が動作しています。同じ日付のページは1つしか作成されません。

---

## コスト見積もり

### DeepSeek API

- 1日1回のAI提案生成
- 1週間1回の週次レビュー
- 月間コスト: 約300-500円

### Google Cloud / AWS（Phase 5）

- Cloud Functions / Lambda: 月間無料枠内
- Cloud Scheduler / EventBridge: 月間約100円

**合計: 月額500円以内**

---

## ライセンス

MIT License

---

## 作者

Hyuma - 2026年Q1目標達成に向けて

---

## サポート

問題が発生した場合は、GitHubのIssuesで報告してください。
