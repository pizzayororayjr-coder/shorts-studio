# Shorts Studio

YouTube Shorts を複数人で共同制作するための Claude Code プラグインです。各メンバーが自分の Claude アカウントで使い、Google Drive の共有フォルダを共通の知識データベースにして、動画報告・アナリティクス分析・成功傾向・企画・統一性チェック・週報・方針管理を全員の Claude から参照できるようにします。

## 必要なもの

- Claude Code（claude.ai アカウントでログイン）
- claude.ai の Google Drive コネクタ（ファイル作成できる権限）
- チームの共有フォルダへの編集者権限

## インストール

```
/plugin marketplace add pizzayororayjr-coder/shorts-studio
/plugin install shorts-studio@shorts-studio-marketplace
```

## コマンド

`/studio-setup`（初期設定）、`/sync`、`/report`、`/analytics`、`/trend`、`/idea`、`/check`、`/weekly`、`/policy`

分析結果は【事実】【仮説】【意見】に分けて保存され、共通制作方針は `/policy` で editor が明示承認したときだけ変更されます。

詳しいインストール手順と運用方法はリポジトリ直下の README.md を参照してください。
