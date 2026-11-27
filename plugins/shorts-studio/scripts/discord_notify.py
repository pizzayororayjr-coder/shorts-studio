#!/usr/bin/env python3
"""Shorts Studio -> Discord お知らせフック（PostToolUse）

Google Drive コネクタの create_file で共有DBにファイルが作られたとき、
ファイル名の種別（報告_ / 企画_ / 週報_ など）を見て Discord の Webhook に
「誰が・何を保存したか」とリンクだけを投稿する。本文は投稿しない。

設定は各自の ~/.claude/shorts-studio/config.json:

  "discord": {
    "enabled": true,
    "webhooks": {
      "default": "https://discord.com/api/webhooks/...",
      "report":  "...", "idea": "...", "analysis": "...", "policy": "..."
    }
  }

カテゴリごとの URL が無ければ default を使う。どちらも無ければ何もしない。
フックの失敗で Claude Code の作業を止めないよう、常に終了コード 0 で終わる。

手動テスト:  python discord_notify.py --test
"""

import json
import os
import re
import sys
import urllib.request

CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".claude", "shorts-studio", "config.json")
WEBHOOK_RE = re.compile(r"^https://(ptb\.|canary\.)?(discord|discordapp)\.com/api/(v\d+/)?webhooks/\d+/[\w-]+")

POLICY_NAMES = ("チャンネル方針", "ターゲット層", "動画構成", "字幕ルール", "演出ルール")

# (ファイル名の先頭, カテゴリ, 絵文字, 表示名, 保存先フォルダ)
KINDS = [
    ("報告_", "report", "📝", "動画報告", "01_動画報告"),
    ("分析_", "report", "📊", "アナリティクス", "02_アナリティクス"),
    ("レシピ_", "report", "🍳", "制作レシピ", "09_制作データ"),
    ("企画_", "idea", "💡", "企画", "04_企画"),
    ("チェック_", "idea", "🔍", "チェック結果", "05_チェック"),
    ("傾向_", "analysis", "📈", "傾向分析", "03_傾向分析"),
    ("週報_", "analysis", "🗓️", "週報", "06_週報"),
    ("提案_", "policy", "🗳️", "方針変更の提案", "07_方針変更提案"),
]


def load_config():
    try:
        with open(CONFIG_PATH, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def classify(title):
    for prefix, cat, emoji, label, folder in KINDS:
        if title.startswith(prefix):
            return cat, emoji, label, folder
    # /policy approve が作る旧版の控え: <方針名>_<旧版>_<YYYYMMDD>
    if re.match(r"^(%s)_.+_\d{8}$" % "|".join(POLICY_NAMES), title):
        name = title.split("_", 1)[0]
        return "policy", "📜", "「%s」の旧版（方針を更新）" % name, "00_方針/_履歴"
    return None


def find_link(obj):
    """tool_response のどこかにある Drive のリンク（または ID）を探す。"""
    stack = [obj]
    file_id = None
    while stack:
        cur = stack.pop()
        if isinstance(cur, str):
            s = cur.strip()
            if s[:1] in "{[":
                try:
                    stack.append(json.loads(s))
                except ValueError:
                    pass
            m = re.search(r"https://(docs|drive)\.google\.com/[^\s\"')\]]+", s)
            if m:
                return m.group(0)
        elif isinstance(cur, dict):
            for key in ("webViewLink", "alternateLink", "viewUrl", "url", "link"):
                v = cur.get(key)
                if isinstance(v, str) and v.startswith("https://"):
                    return v
            if not file_id and isinstance(cur.get("id"), str):
                file_id = cur["id"]
            stack.extend(cur.values())
        elif isinstance(cur, list):
            stack.extend(cur)
    if file_id and re.fullmatch(r"[\w-]{20,}", file_id):
        return "https://drive.google.com/open?id=" + file_id
    return None


def webhook_for(cfg, cat):
    d = cfg.get("discord") or {}
    if d.get("enabled") is False:
        return None
    hooks = d.get("webhooks") or {}
    url = hooks.get(cat) or hooks.get("default")
    if isinstance(url, str) and WEBHOOK_RE.match(url):
        return url
    return None


def post(url, content):
    body = json.dumps(
        {"username": "Shorts Studio", "content": content, "allowed_mentions": {"parse": []}},
        ensure_ascii=False,
    ).encode("utf-8")
    sep = "&" if "?" in url else "?"
    req = urllib.request.Request(
        url + sep + "wait=true",
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "shorts-studio-hook"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode("utf-8") or "{}")


def main():
    cfg = load_config()
    who = cfg.get("member_name") or cfg.get("member_id") or "だれか"

    if "--test" in sys.argv:
        url = webhook_for(cfg, "default")
        if not url:
            print("config.json の discord.webhooks.default に Webhook URL（https://discord.com/api/webhooks/...）がありません")
            return
        res = post(url, "🔔 Shorts Studio のお知らせテスト（%s）" % who)
        print("posted message id=%s" % res.get("id"))
        return

    try:
        # Windows では標準入力が cp932 扱いになるので、バイト列を UTF-8 として読む
        data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        return
    if not re.search(r"__create_file$", data.get("tool_name", "")):
        return
    title = ((data.get("tool_input") or {}).get("title") or "").strip()
    if not title:
        return
    kind = classify(title)
    if not kind:
        return
    cat, emoji, label, folder = kind
    url = webhook_for(cfg, cat)
    if not url:
        return

    link = find_link(data.get("tool_response"))
    text = "%s **%s** が%sを保存しました\n`%s` ｜ %s" % (emoji, who, label, title, folder)
    if link:
        text += "\n<%s>" % link
    post(url, text[:1900])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # フックの失敗で作業を止めない
        if "--test" in sys.argv:
            print("post failed: %s" % e)
    sys.exit(0)
