#!/usr/bin/env python3
"""Shorts Studio: YouTube Analytics 取得スクリプト

チャンネルの管理者が自分の PC で実行し、動画ごとの数値を取得する。
取得結果は標準出力（Markdown または JSON）に出す。共有DB（Google Drive）への保存は
Claude が Drive コネクタで行う。

使い方:
  python yt_analytics.py auth                 初回認証（ブラウザが開く）
  python yt_analytics.py fetch --days 7       直近7日の動画別アナリティクス（Markdown）
  python yt_analytics.py fetch --start 2026-11-01 --end 2026-11-26 --format json
  python yt_analytics.py fetch --days 28 --all-videos   Shorts 以外も含める

必要なもの（~/.claude/shorts-studio/ に置く。リポジトリには絶対に入れない）:
  client_secret.json   Google Cloud で作った OAuth クライアント（デスクトップアプリ）
  youtube_token.json   auth 実行後に自動作成される

依存: pip install google-api-python-client google-auth-oauthlib
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

SCOPES = [
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/youtube.readonly",
]
CONFIG_DIR = Path.home() / ".claude" / "shorts-studio"
CLIENT_SECRET = CONFIG_DIR / "client_secret.json"
TOKEN = CONFIG_DIR / "youtube_token.json"
SHORTS_MAX_SECONDS = 180

METRICS = [
    "views",
    "estimatedMinutesWatched",
    "averageViewDuration",
    "averageViewPercentage",
    "likes",
    "comments",
    "shares",
    "subscribersGained",
    "subscribersLost",
]


def die(msg: str, code: int = 1) -> None:
    print(f"エラー: {msg}", file=sys.stderr)
    sys.exit(code)


def import_google():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        die("Google のライブラリがありません。次を実行してください:\n"
            "  python -m pip install --user google-api-python-client google-auth-oauthlib")
    return Request, Credentials, InstalledAppFlow, build


def find_client_secret() -> Path | None:
    if CLIENT_SECRET.exists():
        return CLIENT_SECRET
    hits = sorted(CONFIG_DIR.glob("client_secret*.json"))
    return hits[0] if hits else None


def get_credentials(interactive: bool):
    Request, Credentials, InstalledAppFlow, _ = import_google()
    creds = None
    legacy = CONFIG_DIR / "token.json"  # 以前の取得スクリプトが作ったトークン（同じ権限）があれば引き継ぐ
    if not TOKEN.exists() and legacy.exists():
        TOKEN.write_text(legacy.read_text(encoding="utf-8"), encoding="utf-8")
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            TOKEN.write_text(creds.to_json(), encoding="utf-8")
            return creds
        except Exception as e:  # refresh token が失効した場合など
            if not interactive:
                die(f"認証の更新に失敗しました（{e}）。`python yt_analytics.py auth` で再認証してください。")
    if not interactive:
        die("まだ認証されていません。`python yt_analytics.py auth` を先に実行してください。")
    secret = find_client_secret()
    if not secret:
        die(f"{CONFIG_DIR} に client_secret*.json がありません。Google Cloud で作った OAuth クライアント（デスクトップアプリ）の JSON を置いてください（ダウンロードしたときの名前のままで構いません）。")
    flow = InstalledAppFlow.from_client_secrets_file(str(secret), SCOPES)
    creds = flow.run_local_server(port=0, open_browser=True)
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(creds.to_json(), encoding="utf-8")
    return creds


def parse_duration(iso: str) -> int:
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def fetch(args) -> dict:
    _, _, _, build = import_google()
    creds = get_credentials(interactive=False)
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    ya = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)

    today = dt.date.today()
    if args.start:
        start = dt.date.fromisoformat(args.start)
        end = dt.date.fromisoformat(args.end) if args.end else today - dt.timedelta(days=1)
    else:
        end = today - dt.timedelta(days=1)
        start = end - dt.timedelta(days=args.days - 1)
    if start > end:
        die("開始日が終了日より後になっています。")

    ch = yt.channels().list(part="snippet,contentDetails,statistics", mine=True).execute()
    if not ch.get("items"):
        die("認証したアカウントに YouTube チャンネルが見つかりません。チャンネルの管理者アカウントで auth してください。")
    channel = ch["items"][0]

    common = dict(ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat())
    totals_resp = ya.reports().query(metrics=",".join(METRICS), **common).execute()
    th = [h["name"] for h in totals_resp.get("columnHeaders", [])]
    totals = dict(zip(th, (totals_resp.get("rows") or [[]])[0])) if totals_resp.get("rows") else {}
    traffic_resp = ya.reports().query(dimensions="insightTrafficSourceType", metrics="views",
                                      sort="-views", **common).execute()
    traffic = [{"source": r[0], "views": int(r[1])} for r in traffic_resp.get("rows", []) or []]

    rows = []
    page = None
    while True:
        resp = ya.reports().query(
            ids="channel==MINE",
            startDate=start.isoformat(),
            endDate=end.isoformat(),
            metrics=",".join(METRICS),
            dimensions="video",
            sort="-views",
            maxResults=200,
            **({"startIndex": page} if page else {}),
        ).execute()
        headers = [h["name"] for h in resp.get("columnHeaders", [])]
        batch = [dict(zip(headers, r)) for r in resp.get("rows", []) or []]
        rows.extend(batch)
        if len(batch) < 200:
            break
        page = len(rows) + 1

    meta = {}
    ids = [r["video"] for r in rows]
    for part in chunks(ids, 50):
        vr = yt.videos().list(part="snippet,contentDetails,statistics", id=",".join(part)).execute()
        for v in vr.get("items", []):
            meta[v["id"]] = v

    videos = []
    for r in rows:
        v = meta.get(r["video"], {})
        sn = v.get("snippet", {})
        secs = parse_duration(v.get("contentDetails", {}).get("duration", ""))
        is_short = 0 < secs <= SHORTS_MAX_SECONDS
        if not args.all_videos and not is_short:
            continue
        published = sn.get("publishedAt", "")
        days_since = None
        if published:
            pub_date = dt.datetime.fromisoformat(published.replace("Z", "+00:00")).date()
            days_since = (today - pub_date).days
        views = int(r.get("views", 0))
        likes = int(r.get("likes", 0))
        st = v.get("statistics", {})
        videos.append({
            "video_id": r["video"],
            "title": sn.get("title", "不明"),
            "published_at": published or None,
            "days_since_publish": days_since,
            "duration_sec": secs or None,
            "is_short": is_short,
            "period": {
                "views": views,
                "estimated_minutes_watched": float(r.get("estimatedMinutesWatched", 0)),
                "average_view_duration_sec": float(r.get("averageViewDuration", 0)),
                "average_view_percentage": float(r.get("averageViewPercentage", 0)),
                "likes": likes,
                "like_rate_percent": round(likes / views * 100, 2) if views else None,
                "comments": int(r.get("comments", 0)),
                "shares": int(r.get("shares", 0)),
                "subscribers_net": int(r.get("subscribersGained", 0)) - int(r.get("subscribersLost", 0)),
            },
            "lifetime": {
                "views": int(st["viewCount"]) if "viewCount" in st else None,
                "likes": int(st["likeCount"]) if "likeCount" in st else None,
                "comments": int(st["commentCount"]) if "commentCount" in st else None,
            },
        })

    return {
        "source": "YouTube Analytics API v2 / YouTube Data API v3",
        "fetched_at": dt.datetime.now().astimezone().isoformat(timespec="minutes"),
        "channel": {
            "id": channel["id"],
            "title": channel["snippet"].get("title"),
            "subscribers": int(channel["statistics"]["subscriberCount"]) if not channel["statistics"].get("hiddenSubscriberCount") else None,
        },
        "period": {"start": start.isoformat(), "end": end.isoformat()},
        "channel_totals": totals,
        "traffic_sources": traffic,
        "filter": "all" if args.all_videos else f"shorts (<= {SHORTS_MAX_SECONDS}s)",
        "notes": [
            "期間の数値は YouTube Analytics の集計（日付は YouTube 側の基準日）。直近2〜3日分は確定前で後から増えることがある。",
            "スワイプされずに視聴された割合（視聴継続率）は API で取得していないため不明。",
            "lifetime は取得時点の累計（YouTube Data API）。",
        ],
        "videos": videos,
    }


def fmt(x, suffix=""):
    if x is None:
        return "不明"
    if isinstance(x, float):
        return f"{x:.1f}{suffix}"
    return f"{x}{suffix}"


def to_markdown(data: dict) -> str:
    p = data["period"]
    out = [
        f"# YouTube アナリティクス取得結果（{p['start']}〜{p['end']}）",
        "",
        f"- チャンネル: {data['channel']['title']}（登録者 {fmt(data['channel']['subscribers'])}）",
        f"- 対象: {data['filter']} / {len(data['videos'])} 本",
        f"- 取得日時: {data['fetched_at']}",
        f"- 出典: {data['source']}",
        "",
        "| 動画 | 動画ID | 公開後日数 | 尺（秒） | 視聴回数 | 維持率 | 平均視聴時間（秒） | 視聴継続率 | 高評価率 | コメント | 共有 | 登録増 |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for v in data["videos"]:
        pr = v["period"]
        title = v["title"].replace("|", "｜")
        out.append(
            f"| {title} | {v['video_id']} | {fmt(v['days_since_publish'])} | {fmt(v['duration_sec'])} | "
            f"{pr['views']} | {fmt(pr['average_view_percentage'], '%')} | {fmt(pr['average_view_duration_sec'])} | 不明 | "
            f"{fmt(pr['like_rate_percent'], '%')} | {pr['comments']} | {pr['shares']} | {pr['subscribers_net']} |"
        )
    if not data["videos"]:
        out.append("| （この期間に再生のあった対象動画はありません） | | | | | | | | | | | |")
    t = data.get("channel_totals") or {}
    if t:
        out += ["", "## チャンネル全体（この期間・長尺含む）", "",
                "| 視聴回数 | 総再生時間（分） | 平均視聴時間（秒） | 維持率 | 高評価 | コメント | 共有 | 登録者増 | 登録者減 |",
                "|---|---|---|---|---|---|---|---|---|",
                f"| {t.get('views', '不明')} | {t.get('estimatedMinutesWatched', '不明')} | {t.get('averageViewDuration', '不明')} | "
                f"{fmt(t.get('averageViewPercentage'), '%')} | {t.get('likes', '不明')} | {t.get('comments', '不明')} | "
                f"{t.get('shares', '不明')} | {t.get('subscribersGained', '不明')} | {t.get('subscribersLost', '不明')} |"]
    if data.get("traffic_sources"):
        out += ["", "## トラフィック元（この期間）", "", "| 流入元 | 視聴回数 |", "|---|---|"]
        out += [f"| {s['source']} | {s['views']} |" for s in data["traffic_sources"]]
    out += ["", "## 注意"] + [f"- {n}" for n in data["notes"]]
    return "\n".join(out) + "\n"


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="Shorts Studio: YouTube Analytics 取得")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("auth", help="初回認証（ブラウザが開く）")
    f = sub.add_parser("fetch", help="動画別アナリティクスを取得")
    f.add_argument("--days", type=int, default=7, help="直近 N 日（既定 7、終了日は昨日）")
    f.add_argument("--start", help="開始日 YYYY-MM-DD")
    f.add_argument("--end", help="終了日 YYYY-MM-DD（既定は昨日）")
    f.add_argument("--format", choices=["md", "json"], default="md")
    f.add_argument("--all-videos", action="store_true", help="Shorts 以外も含める")
    args = ap.parse_args()

    if args.cmd == "auth":
        get_credentials(interactive=True)
        print(f"認証できました。トークンを {TOKEN} に保存しました。")
        return

    try:
        data = fetch(args)
    except Exception as e:
        msg = str(e)
        if "accessNotConfigured" in msg or "has not been used" in msg:
            die("Google Cloud で YouTube Data API v3 と YouTube Analytics API の両方を有効にしてください。\n" + msg)
        die(msg)
    print(json.dumps(data, ensure_ascii=False, indent=2) if args.format == "json" else to_markdown(data), end="")


if __name__ == "__main__":
    main()
