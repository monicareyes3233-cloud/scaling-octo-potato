#!/usr/bin/env python3
"""Fetch private YouTube Analytics metrics and produce a cautious content review."""
import json
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/yt-analytics.readonly"]
OUT = Path("reports")
OUT.mkdir(exist_ok=True)

def main():
    required = ["YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"]
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        raise SystemExit("Missing required GitHub Actions secrets: " + ", ".join(missing))

    credentials = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=SCOPES,
    )
    analytics = build("youtubeAnalytics", "v2", credentials=credentials, cache_discovery=False)
    end = date.today() - timedelta(days=1)
    start = end - timedelta(days=27)

    report = {
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "status": "ok",
        "headers": [],
        "rows": [],
        "note": "YouTube Analytics data can be delayed. Use watch time and average view duration alongside views; small samples are not reliable evidence of a winning format.",
    }

    try:
        result = analytics.reports().query(
            ids="channel==MINE",
            startDate=start.isoformat(),
            endDate=end.isoformat(),
            metrics="views,estimatedMinutesWatched,averageViewDuration,likes,subscribersGained,subscribersLost",
            dimensions="video",
            sort="-views",
            maxResults=50,
        ).execute()
        report["headers"] = [h.get("name") for h in result.get("columnHeaders", [])]
        report["rows"] = result.get("rows", [])
    except (HttpError, RefreshError) as exc:
        report["status"] = "unavailable"
        report["error"] = str(exc)[:1200]

    (OUT / "youtube-analytics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    lines = [
        "# BrightBaby Cartoons — private YouTube Analytics",
        "",
        f"Period: {report['start_date']} to {report['end_date']}",
        f"Updated: {report['fetched_at_utc']}",
        f"Status: {report['status']}",
        "",
    ]
    if report["status"] == "ok" and report["rows"]:
        headers = report["headers"]
        lines += ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
        for row in report["rows"]:
            lines.append("| " + " | ".join(str(v) for v in row) + " |")
        lines += ["", "## Content review", ""]
        views_index = headers.index("views") if "views" in headers else None
        if views_index is not None:
            total_views = sum(int(row[views_index]) for row in report["rows"])
            lines.append(f"- Views across returned videos: {total_views}")
            if len(report["rows"]) < 5 or total_views < 100:
                lines.append("- Sample is still small. Keep testing a mix of original stories, early-learning videos and healthy-habit content; do not overreact to small view differences.")
            else:
                lines.append("- Compare average view duration and watch time before repeating a topic. Do not select winners by views alone.")
    elif report["status"] == "ok":
        lines.append("No video-level rows were returned for this period. Keep collecting data; do not infer that videos have no audience.")
    else:
        lines += ["Private Analytics data could not be retrieved. Check the workflow log and confirm the refresh token still grants YouTube Analytics read-only access.", "", report.get("error", "No error detail returned.")]
    lines += ["", report["note"], ""]
    (OUT / "youtube-analytics.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Private YouTube Analytics status: {report['status']}; rows: {len(report['rows'])}")

if __name__ == "__main__":
    main()
