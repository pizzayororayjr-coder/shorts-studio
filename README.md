# Shorts Studio — YouTube Shorts 共同制作プラグイン（Claude Code）

チームの各メンバーが **それぞれ自分の Claude アカウント** で使い、**Google Drive の共有フォルダ** を共通の知識データベースにして、報告・分析・企画・チェックの結果を全員の Claude から参照できるようにするプラグインです。

## コマンド

| コマンド | 内容 | 共有DBへの書き込み |
|---|---|---|
| `/studio-setup` | 初期設定（個人設定・共有フォルダ確認／初回作成） | 初回のみフォルダ作成 |
| `/sync` | 最新の制作方針・分析結果・提案状況を取得 | なし（読み取りのみ） |
| `/report` | 動画の実績と制作内容を報告・保存 | `01_動画報告/<自分>/` |
| `/recipe` | 作り方・使ったツールと設定（プロンプト等）・素材ファイル・台本を残す | `09_制作データ/<動画>/` |
| `/analytics` | 自分のアナリティクスを分析 | `02_アナリティクス/<自分>/` |
| `/trend` | 全メンバーの動画の成功傾向を分析 | `03_傾向分析/` |
| `/idea` | 方針に沿った企画を提案 | `04_企画/` |
| `/check` | 台本・字幕・演出の統一性チェック | `05_チェック/`（必要時） |
| `/weekly` | チーム全体の週間レポート | `06_週報/` |
| `/policy` | 方針の閲覧・変更提案・承認 | `00_方針/`（editor の明示承認時のみ）, `07_方針変更提案/` |

他のプラグインとコマンド名が重なる場合は `/shorts-studio:report` のように名前空間付きで呼び出してください。

## 設計上の約束

- **事実と仮説の区別**: すべての分析は【事実】【仮説】（確度 低/中/高・根拠・検証方法）【意見】に分けて記録します。サンプルが少ない場合は結論を出しません。
- **方針は勝手に変わらない**: 分析系コマンドは方針ファイルを編集できず、`07_方針変更提案/` に提案を出すだけです。方針の書き換えは `/policy approve` で、`role: editor` のメンバーがチャットで明示的に承認した場合に限られ、旧版は `00_方針/_履歴/` に保存されます。
- **衝突しない書き込み**: 各メンバーは自分のファイルだけを更新し、集計は日付付きの新規ファイルとして作ります。
- ルールの本体は [`plugins/shorts-studio/skills/studio-rules/`](plugins/shorts-studio/skills/studio-rules/SKILL.md) にあります。

## 必要なもの（メンバー全員）

1. Claude の個人プラン（Pro など）と **Claude Code**（claude.ai アカウントでログイン）
2. claude.ai の **設定 → コネクタ** で **Google Drive** を接続（ファイル作成ができる権限で）
3. チームの共有フォルダへの **編集者** 権限

> Google Drive コネクタでファイル作成ができない環境では、各コマンドが保存内容とファイル名を表示するので、手動で Drive に保存してください。

## インストール

### 配布者（このフォルダを GitHub に置く場合）

```
git init
git add .
git commit -m "Shorts Studio plugin v1.0.0"
git remote add origin https://github.com/pizzayororayjr-coder/shorts-studio.git
git push -u origin main
```

### 各メンバー（Claude Code 内で実行）

```
/plugin marketplace add pizzayororayjr-coder/shorts-studio
/plugin install shorts-studio@shorts-studio-marketplace
```

GitHub を使わない場合は、このフォルダ（`shorts-studio/`）を ZIP などで渡し、展開先のパスを指定します:

```
/plugin marketplace add C:\path\to\shorts-studio
/plugin install shorts-studio@shorts-studio-marketplace
```

インストール後、Claude Code を再起動してください。

## はじめかた

1. **チームの最初の 1 人**（editor）: `/studio-setup ShortsStudio_共有DB` → 共有DBと 5 つの方針ファイル（チャンネル方針・ターゲット層・動画構成・字幕ルール・演出ルール）を作成 → Drive でフォルダをメンバーに共有
2. **他のメンバー**: `/studio-setup ShortsStudio_共有DB` → 既存フォルダを確認して個人設定を保存
3. 全員: 作業前に `/sync`、台本ができたら `/check`、動画を作ったら `/recipe`（作り方・プロンプト・素材）、公開後に `/report`
4. 週に 1 回、担当者が `/weekly`、月に 1〜2 回 `/trend`

## YouTube アナリティクスの自動取得（チャンネル管理者のみ）

チャンネルの管理者が 1 回設定すれば、`/analytics` が YouTube API から動画別の数値を自動で取得し、共有DBの `02_アナリティクス/_自動取得/` に保存します。他のメンバーは設定不要で、そのファイルを読んで分析します。

### 1. Google Cloud の準備（初回のみ・15〜30 分）

1. https://console.cloud.google.com/ にチャンネル管理者の Google アカウントでログインし、新しいプロジェクトを作る（名前は例: `shorts-studio`）。
2. 「API とサービス → ライブラリ」で **YouTube Data API v3** と **YouTube Analytics API** の 2 つを有効にする。
3. 「API とサービス → OAuth 同意画面」（Google Auth Platform）を設定する。
   - ユーザーの種類: 外部
   - アプリ名・サポートメール: 任意
   - 対象ユーザー（テストユーザー）に自分の Google アカウントを追加
   - 公開ステータスが「テスト」のままだと **7 日ごとに再認証が必要** になる。自分だけで使うなら「本番環境に公開」にしておくと楽（Google の審査は不要。認証時に「確認されていないアプリ」と表示されるので「詳細 → 移動」で進む）。
4. 「認証情報 → 認証情報を作成 → OAuth クライアント ID」で、種類 **デスクトップアプリ** を作り、JSON をダウンロードする。
5. ダウンロードした JSON を `%USERPROFILE%\.claude\shorts-studio\client_secret.json`（macOS/Linux: `~/.claude/shorts-studio/client_secret.json`）という名前で置く。**このファイルは共有DBや GitHub に置かないこと。**

### 2. ライブラリのインストールと認証

```
python -m pip install --user google-api-python-client google-auth-oauthlib
python <プラグインのフォルダ>/scripts/yt_analytics.py auth
```

ブラウザが開くので、チャンネルを管理している Google アカウントでログインして許可します。トークンは `~/.claude/shorts-studio/youtube_token.json` に保存されます。

### 3. 使い方

`/shorts-studio:analytics 直近7日` のように実行すると、Claude がスクリプトで取得 → 生データを `_自動取得/` に保存 → 分析を `02_アナリティクス/<自分>/` に保存します。スクリプト単体でも動きます:

```
python <プラグインのフォルダ>/scripts/yt_analytics.py fetch --days 7
```

- 取得できる指標: 視聴回数、維持率（平均視聴率）、平均視聴時間、高評価・高評価率、コメント、共有、登録者の増減、累計視聴回数など
- 取得できない指標: 視聴継続率（スワイプされずに視聴された割合）。必要なら YouTube Studio の CSV で補う
- 直近 2〜3 日分は YouTube 側で集計が確定しておらず、後から数値が増えることがあります
- Shorts の判定は尺 180 秒以下。長尺動画も含めるときは `--all-videos`

## Discord へのお知らせ（任意）

共有DBにファイルが保存されると、チームの Discord に「誰が・何を保存したか」とリンクが自動で投稿されます。本文は投稿されないので、中身は Drive で確認します。

| ファイル名の先頭 | 種類（`webhooks` のキー） | おすすめチャンネル |
|---|---|---|
| `報告_` `分析_` `レシピ_` | `report` | `#報告` |
| `企画_` `チェック_` | `idea` | `#企画` |
| `傾向_` `週報_` | `analysis` | `#分析・週報` |
| `提案_`、方針の更新（`_履歴` への旧版保存） | `policy` | `#方針` |

### 設定（各メンバー）

1. Discord の各チャンネル → ⚙️ チャンネルの編集 → 連携サービス → ウェブフック → 新しいウェブフック → **ウェブフック URL をコピー**（`https://discord.com/api/webhooks/...` の形。チャンネルのリンクではない）
2. `~/.claude/shorts-studio/config.json` に追記（チャンネルを分けないなら `default` だけで可）:

   ```json
   "discord": {
     "enabled": true,
     "webhooks": {
       "default": "https://discord.com/api/webhooks/...",
       "report": "...", "idea": "...", "analysis": "...", "policy": "..."
     }
   }
   ```

3. 確認: `python <プラグインのフォルダ>/scripts/discord_notify.py --test`

- Webhook URL を知っている人は誰でもそのチャンネルに投稿できます。共有DB・GitHub・チャットには貼らず、各自の `config.json` にだけ置いてください。
- 一時的に止めるときは `"enabled": false`。
- Python（`python` または `python3`）が必要です。

## 個人設定

`~/.claude/shorts-studio/config.json`（Windows: `%USERPROFILE%\.claude\shorts-studio\config.json`）に保存されます。共有DBには書き込まれません。`/sync` のキャッシュは同じフォルダの `cache/` に置かれます。

## 更新の配布

`plugins/shorts-studio/.claude-plugin/plugin.json` と `.claude-plugin/marketplace.json` の `version` を上げて push すると、メンバーは `/plugin marketplace update shorts-studio-marketplace` で更新できます。

## 構成

```
shorts-studio/
├── .claude-plugin/marketplace.json
├── README.md
└── plugins/shorts-studio/
    ├── .claude-plugin/plugin.json
    ├── commands/   studio-setup, sync, report, recipe, analytics, trend, idea, check, weekly, policy
    ├── hooks/      hooks.json（保存時に Discord へお知らせ）
    ├── scripts/    yt_analytics.py（YouTube API から取得）, discord_notify.py（Discord 投稿）
    └── skills/studio-rules/
        ├── SKILL.md
        └── references/  drive-structure.md, evidence-rules.md, templates.md
```
