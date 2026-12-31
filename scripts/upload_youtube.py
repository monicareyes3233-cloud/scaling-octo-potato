#!/usr/bin/env python3
"""Upload the rendered BrightBaby Short to YouTube using OAuth refresh credentials."""
import json
import os
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

VIDEO = Path("output/brightbaby_short.mp4")
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def main():
    if not VIDEO.is_file():
        raise SystemExit(f"Rendered video not found: {VIDEO}")

    required = ["YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"]
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        raise SystemExit("Missing GitHub Actions secrets: " + ", ".join(missing))

    credentials = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=SCOPES,
    )
    youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)

    metadata_path = Path("output/video_metadata.json")
    if metadata_path.is_file():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    else:
        metadata = {
            "title": "Milo Learns to Share 💙 | A Friendship Story for Kids | BrightBaby Cartoons",
            "description": "An original BrightBaby Cartoons story about kindness, friendship and sharing.",
            "tags": ["BrightBaby Cartoons", "kids cartoons", "friendship", "sharing", "kindness", "shorts"],
        }
    title = metadata["title"]
    description = metadata["description"] + "\n\n#BrightBabyCartoons #KidsCartoons #Friendship #Sharing #Shorts"
    tags = metadata["tags"]
    request = youtube.videos().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": title,
                "description": description,
                "categoryId": "22",
                "tags": tags,
            },
            "status": {
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": True,
            },
        },
        media_body=MediaFileUpload(str(VIDEO), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True),
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"YouTube upload progress: {int(status.progress() * 100)}%")

    video_id = response.get("id")
    if not video_id:
        raise SystemExit(f"YouTube did not return a video ID: {response}")
    print(f"UPLOAD_SUCCESS video_id={video_id}")
    print(f"PUBLIC_URL=https://youtu.be/{video_id}")

    thumbnail = Path("output/thumbnail.jpg")
    if thumbnail.is_file():
        try:
            youtube.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(thumbnail), mimetype="image/jpeg"),
            ).execute()
            print("THUMBNAIL_SUCCESS")
        except HttpError as exc:
            print(f"THUMBNAIL_WARNING: YouTube did not accept the custom thumbnail: {exc}")

if __name__ == "__main__":
    main()
