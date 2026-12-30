#!/usr/bin/env python3
"""Fetch public BrightBaby Cartoons channel/video statistics using YouTube Data API v3."""
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API_KEY = os.environ["YOUTUBE_API_KEY"]
HANDLE = "@BrightBabyCartoons-z7h"
BASE = "https://www.googleapis.com/youtube/v3"

def api(resource, params):
    query = urllib.parse.urlencode({**params, "key": API_KEY})
    url = f"{BASE}/{resource}?{query}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

def main():
    channel_data = api("channels", {
        "part": "snippet,statistics,contentDetails",
        "forHandle": HANDLE,
    })
    items = channel_data.get("items", [])
    if not items:
        raise SystemExit(f"No YouTube channel found for handle {HANDLE}")
    channel = items[0]
    stats = channel.get("statistics", {})
    uploads = channel["contentDetails"]["relatedPlaylists"]["uploads"]

    playlist = api("playlistItems", {
        "part": "contentDetails,snippet",
        "playlistId": uploads,
        "maxResults": 50,
    })
    video_ids = [x["contentDetails"]["videoId"] for x in playlist.get("items", [])]
    videos = []
    for start in range(0, len(video_ids), 50):
        result = api("videos", {
            "part": "snippet,statistics,status",
            "id": ",".join(video_ids[start:start + 50]),
        })
        for item in result.get("items", []):
            s = item.get("statistics", {})
            videos.append({
                "video_id": item["id"],
                "title": item["snippet"].get("title"),
                "published_at": item["snippet"].get("publishedAt"),
                "privacy_status": item.get("status", {}).get("privacyStatus"),
                "views": int(s.get("viewCount", 0)),
                "likes": int(s.get("likeCount", 0)),
                "comments": int(s.get("commentCount", 0)),
                "url": f"https://youtu.be/{item['id']}",
            })

    report = {
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "channel": {
            "title": channel["snippet"].get("title"),
            "channel_id": channel["id"],
            "custom_url": channel["snippet"].get("customUrl"),
            "subscriber_count": int(stats.get("subscriberCount", 0)) if "subscriberCount" in stats else None,
            "view_count": int(stats.get("viewCount", 0)),
            "video_count": int(stats.get("videoCount", 0)),
            "hidden_subscriber_count": stats.get("hiddenSubscriberCount", False),
        },
        "videos": videos,
        "note": "Public YouTube Data API statistics only. Private YouTube Analytics metrics require owner OAuth authorisation.",
    }
    out = Path("reports")
    out.mkdir(exist_ok=True)
    (out / "youtube-public-stats.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = [
        "# BrightBaby Cartoons — YouTube public statistics",
        "",
        f"Updated: {report['fetched_at_utc']}",
        "",
        f"- Channel: {report['channel']['title']}",
        f"- Subscribers: {report['channel']['subscriber_count'] if report['channel']['subscriber_count'] is not None else 'Hidden'}",
        f"- Lifetime channel views: {report['channel']['view_count']:,}",
        f"- Public video count: {report['channel']['video_count']:,}",
        "",
        "## Latest videos",
        "",
        "| Video | Published (UTC) | Visibility | Views | Likes | Comments |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for v in videos:
        title = (v["title"] or "").replace("|", "\\|")
        lines.append(f"| [{title}]({v['url']}) | {v['published_at']} | {v['privacy_status']} | {v['views']:,} | {v['likes']:,} | {v['comments']:,} |")
    lines += ["", report["note"], ""]
    (out / "youtube-public-stats.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved public statistics for {report['channel']['title']} ({len(videos)} latest videos).")

if __name__ == "__main__":
    main()
