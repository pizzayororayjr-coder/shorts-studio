# 共有DB（Google Drive）の構成

## フォルダ構成

ルートフォルダ名は各自の `config.json` の `drive_root_folder_name`（既定: `ShortsStudio_共有DB`）。

```
ShortsStudio_共有DB/
├── 00_方針/                  共通制作方針（/policy でのみ変更）
│   ├── チャンネル方針          方向性・コンセプト・禁止事項
│   ├── ターゲット層            視聴者像・視聴シーン
│   ├── 動画構成               尺・フック・展開・CTA の型
│   ├── 字幕ルール             フォント・色・位置・文字数・表記ゆれ
│   ├── 演出ルール             BGM・SE・カット割り・テンポ・サムネ/冒頭フレーム
│   ├── 変更履歴               いつ・誰が・何を・どの提案に基づき変えたか
│   └── _履歴/                 変更前の版（方針名_vX_YYYYMMDD）
├── 01_動画報告/               /report の保存先（メンバー別サブフォルダ）
│   └── <member_id>/
├── 02_アナリティクス/          /analytics の保存先（メンバー別サブフォルダ）
│   ├── <member_id>/
│   └── _自動取得/            YouTube API から取得した生データ（チャンネル管理者が保存）
├── 03_傾向分析/               /trend の保存先
├── 04_企画/                   /idea の保存先
├── 05_チェック/               /check の保存先
├── 06_週報/                   /weekly の保存先
├── 07_方針変更提案/            分析系コマンドが作る提案。採否は /policy
├── 08_同期スナップショット/     /sync が作る「最新の要約」（任意）
└── 09_制作データ/              /recipe の保存先（動画ごとのフォルダ）
    └── <公開日YYYYMMDD>_<短いタイトル>/
        ├── レシピ_…            作り方・ツール設定・プロンプト・台本
        └── 素材/               スクリプト・プロンプト・画像・音声・動画など
```

## ファイル名

`<種別>_<YYYYMMDD>_<member_id>_<短い識別子>`

例:
- `報告_20261127_tanaka_朝ルーティン3選`
- `分析_20261127_tanaka_直近7日`
- `傾向_20261127_tanaka_全体`（作成者が誰でも、集計は全員分）
- `週報_2026W48_suzuki`
- `提案_20261127_tanaka_冒頭1秒に結論`
- `レシピ_20261125_aoki_MarbleRun`（`09_制作データ/20261125_MarbleRun/` の中）

日付は `config.json` の timezone 基準。

## ドキュメントのヘッダー（全ファイル共通・先頭に必ず記載）

```
---
ss_type: report | analytics | trend | idea | check | weekly | proposal | policy | sync | recipe
ss_version: 1
author: <member_id>
author_name: <member_name>
created: 2026-11-27T21:00+09:00
updated: 2026-11-27T21:00+09:00
policy_version: <参照した方針の版。例 channel-v3>
period: <対象期間。該当する場合>
video_ids: [<対象動画ID>]
status: draft | final | proposed | accepted | rejected | testing
---
```

他の Claude は `ss_type` と `created` で検索・並べ替えを行う。ヘッダーを省略・改変しないこと。

## ファイル形式

- 原則 Google ドキュメント（コネクタが Markdown テキストしか扱えない場合はテキストファイル）。
- **アップロード時の形式は必ずプレーンテキスト（`text/plain`）にする。** Markdown（`text/markdown`）で送ると、Google ドキュメントへの変換時に先頭の `---` が区切り線として解釈され、ヘッダーの各行が 1 つの見出しにまとまってしまう（2026-11-27 の接続テストで確認）。プレーンテキストならヘッダーが 1 行ずつ保たれ、他の Claude が `ss_type:` などを読み取れる。
  - Google Drive コネクタの `create_file` を使う場合: `contentMimeType: "text/plain"` と `textContent` を指定する（Google ドキュメントへの自動変換はそのままでよい）。
  - この形式では Markdown 表は表に変換されず、`| 列 | 列 |` のテキストのまま保存される。読み取り時は Markdown 表として解釈すればよい。
- 数値データは本文中の Markdown 表に書く。集計しやすいように列名は `references/templates.md` の表と同じにそろえる。

## 方針の版番号

各方針ファイルのヘッダーに `policy_version`（例 `structure-v4`）を持つ。/policy で変更するたびに +1。報告・チェックには参照した版を書き、後で「どの方針の下で作った動画か」が分かるようにする。
