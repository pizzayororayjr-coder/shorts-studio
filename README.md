# Shorts Studio — YouTube Shorts 共同制作プラグイン（Claude Code）

チームの各メンバーが **それぞれ自分の Claude アカウント** で使い、**Google Drive の共有フォルダ** を共通の知識データベースにして、報告・分析・企画・チェックの結果を全員の Claude から参照できるようにするプラグインです。

## コマンド

| コマンド | 内容 | 共有DBへの書き込み |
|---|---|---|
| `/studio-setup` | 初期設定（個人設定・共有フォルダ確認／初回作成） | 初回のみフォルダ作成 |
| `/sync` | 最新の制作方針・分析結果・提案状況を取得 | なし（読み取りのみ） |
| `/report` | 動画の実績と制作内容を報告・保存 | `01_動画報告/<自分>/` |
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
3. 全員: 作業前に `/sync`、動画公開後に `/report`、台本ができたら `/check`
4. 週に 1 回、担当者が `/weekly`、月に 1〜2 回 `/trend`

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
    ├── commands/   studio-setup, sync, report, analytics, trend, idea, check, weekly, policy
    └── skills/studio-rules/
        ├── SKILL.md
        └── references/  drive-structure.md, evidence-rules.md, templates.md
```
