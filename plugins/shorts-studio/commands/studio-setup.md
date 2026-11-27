---
description: Shorts Studio の初期設定（個人設定の作成・共有Driveフォルダの確認／初回作成）
argument-hint: "[共有フォルダ名 または Drive フォルダURL]"
---

# /studio-setup — 初期設定

まず `shorts-studio:studio-rules` スキルを読み込み、そのルールに従うこと。

引数: $ARGUMENTS

## 手順

1. **Google Drive コネクタの確認**
   利用可能なツールに Google Drive 系の MCP ツールがあるか確認する。無ければ次を案内して終了:
   - claude.ai → 設定 → コネクタ で Google Drive を接続
   - Claude Code を claude.ai アカウント（Pro 等）でログイン（`/login`）し直す
   - 再度 `/shorts-studio:studio-setup`

2. **個人設定の聞き取り**（既存の `~/.claude/shorts-studio/config.json` があれば読み込んで差分だけ聞く）
   - 表示名、半角ID（`member_id`）、チャンネル名、共有フォルダ名（引数があればそれ）、役割（`member` / `editor`。方針を承認・更新できる人だけ editor）
   - timezone は既定 `Asia/Tokyo`
   - Discord のお知らせ（任意）: チームの Discord サーバーに Webhook があれば、URL をチャットに貼らずに自分で `config.json` の `discord.webhooks.default`（種類別にするなら `report` / `idea` / `analysis` / `policy`）へ書くよう案内する。設定後は `python <プラグインのパス>/scripts/discord_notify.py --test` で届くか確認できる。

3. **共有フォルダの確認**
   - Drive で共有フォルダを検索し、`00_方針/` が存在するか確認する。
   - **存在する場合（2人目以降のメンバー）**: フォルダIDを記録し、方針ファイルが読めることを確認する。何も作成・変更しない。
   - **存在しない場合（チームの最初の1人）**: ユーザーに「新しく共有DBを作りますか？」と確認し、了承されたら `drive-structure.md` のフォルダ構成と、`templates.md` の「方針ファイル」雛形で 5 つの方針ファイル（チャンネル方針・ターゲット層・動画構成・字幕ルール・演出ルール）と「変更履歴」を作る。方針の中身はユーザーに聞き取って埋める（分からない項目は「未決定」と書き、推測で埋めない）。各方針の `policy_version` は `<名前>-v1`。
   - フォルダ作成ができないコネクタの場合は、Drive 上で手動作成してほしいフォルダ一覧を提示する。

4. **設定ファイルの保存**
   `~/.claude/shorts-studio/config.json`（Windows は `%USERPROFILE%\.claude\shorts-studio\config.json`）に保存する。共有DBには個人設定を書かない。

5. **自分のサブフォルダ** `01_動画報告/<member_id>/` と `02_アナリティクス/<member_id>/` が無ければ作成する。

6. **完了報告**
   - 設定内容、共有フォルダの状態、次の一歩（`/shorts-studio:sync` で方針を取得）を伝える。
   - 共有DBを新規作成した場合は「Drive でこのフォルダをチームメンバーに『編集者』として共有してください」と伝える（共有操作はユーザー自身が行う）。
