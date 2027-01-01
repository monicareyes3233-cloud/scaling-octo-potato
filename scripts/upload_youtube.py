#!/usr/bin/env python3
"""Upload one BrightBaby Short per GitHub Actions run, with a durable release marker."""
import json
import os
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

VIDEO = Path("output/brightbaby_short.mp4")
RELEASE = "brightbaby-latest"


def gh(*args, capture=False):
    return subprocess.run(
        ["gh", *args],
        check=True,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )


def release_asset_names():
    result = gh("release", "view", RELEASE, "--json", "assets", "-q", ".assets[].name", capture=True)
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


def upload_marker(marker_name):
    names = release_asset_names()
    if marker_name not in names:
        return None
    gh("release", "download", RELEASE, "--pattern", marker_name, "--dir", "output")
    return json.loads((Path("output") / marker_name).read_text(encoding="utf-8"))


def save_marker(marker_name, data):
    marker_path = Path("output") / marker_name
    marker_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    gh("release", "upload", RELEASE, str(marker_path), "--clobber")
    return marker_path


def public_api(resource, params):
    api_key = os.environ["YOUTUBE_API_KEY"]
    query = urllib.parse.urlencode({**params, "key": api_key})
    request = urllib.request.Request(
        f"https://www.googleapis.com/youtube/v3/{resource}?{query}",
        headers={"Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def find_existing_video(run_id):
    # Search the channel's latest uploads for this exact workflow-run marker.
    # This is a second deduplication layer if a release marker is lost.
    channel_data = public_api("channels", {"part": "contentDetails", "forHandle": "@BrightBabyCartoons-z7h"})
    channels = channel_data.get("items", [])
    if not channels:
        raise SystemExit("Could not resolve the BrightBaby Cartoons channel for duplicate checking.")
    uploads_playlist = channels[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    playlist = public_api("playlistItems", {
        "part": "contentDetails",
        "playlistId": uploads_playlist,
        "maxResults": "50",
    })
    ids = [item["contentDetails"]["videoId"] for item in playlist.get("items", [])]
    for start in range(0, len(ids), 50):
        batch = public_api("videos", {
            "part": "snippet",
            "id": ",".join(ids[start:start + 50]),
        })
        for item in batch.get("items", []):
            description = item.get("snippet", {}).get("description", "")
            if f"BrightBaby workflow run: {run_id}" in description:
                return item["id"]
    return None


def verify_video(video_id):
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        raise SystemExit("Missing YOUTUBE_API_KEY; cannot independently verify the uploaded video's public status.")
    query = urllib.parse.urlencode({"part": "snippet,status", "id": video_id, "key": api_key})
    request = urllib.request.Request(
        f"https://www.googleapis.com/youtube/v3/videos?{query}",
        headers={"Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    items = payload.get("items", [])
    if not items:
        raise SystemExit(f"YouTube API could not find uploaded video {video_id}.")
    item = items[0]
    privacy = item.get("status", {}).get("privacyStatus")
    category = item.get("snippet", {}).get("categoryId")
    made_for_kids = item.get("status", {}).get("madeForKids")
    self_declared = item.get("status", {}).get("selfDeclaredMadeForKids")
    if privacy != "public" or category != "1" or not (made_for_kids is True or self_declared is True):
        raise SystemExit(
            f"YouTube verification failed for {video_id}: privacy={privacy}, "
            f"category_id={category}, made_for_kids={made_for_kids}, self_declared={self_declared}"
        )
    print(f"YOUTUBE_VERIFIED video_id={video_id} privacy=public category_id=1 made_for_kids=true")


def main():
    if not VIDEO.is_file():
        raise SystemExit(f"Rendered video not found: {VIDEO}")

    required = ["YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN", "YOUTUBE_API_KEY", "GH_TOKEN", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_SHA"]
    missing = [name for name in required if not os.environ.get(name)]
    if missing:
        raise SystemExit("Missing required GitHub Actions environment values: " + ", ".join(missing))

    # Ensure the public release exists before reserving this run's upload.
    try:
        gh("release", "view", RELEASE, capture=True)
    except subprocess.CalledProcessError:
        gh("release", "create", RELEASE, "--title", "BrightBaby Latest Short", "--notes", "Latest automatically rendered BrightBaby cartoon short and run manifest.")

    run_id = os.environ["GITHUB_RUN_ID"]
    run_attempt = int(os.environ["GITHUB_RUN_ATTEMPT"])
    commit_sha = os.environ["GITHUB_SHA"]
    marker_name = f"youtube-upload-run-{run_id}.json"

    existing = upload_marker(marker_name)
    if existing:
        if existing.get("state") == "uploaded" and existing.get("video_id"):
            existing["run_attempt"] = run_attempt
            existing["commit_sha"] = commit_sha
            save_marker(marker_name, existing)
            verify_video(existing["video_id"])
            Path("output/youtube-upload.json").write_text(json.dumps(existing, indent=2), encoding="utf-8")
            print(f"UPLOAD_ALREADY_COMPLETED video_id={existing['video_id']}")
            print(f"PUBLIC_URL=https://www.youtube.com/watch?v={existing['video_id']}")
            return
        recovered_video_id = find_existing_video(run_id)
        if recovered_video_id:
            completed = {
                "state": "uploaded",
                "run_id": run_id,
                "run_attempt": run_attempt,
                "commit_sha": commit_sha,
                "video_asset": VIDEO.name,
                "video_id": recovered_video_id,
                "url": f"https://www.youtube.com/watch?v={recovered_video_id}",
                "deduplicated_by": "recent_channel_video_run_marker_after_interrupted_upload",
                "privacy_status_requested": "public",
                "made_for_kids_requested": True,
                "category_id_requested": "1",
            }
            save_marker(marker_name, completed)
            verify_video(recovered_video_id)
            Path("output/youtube-upload.json").write_text(json.dumps(completed, indent=2), encoding="utf-8")
            print(f"UPLOAD_RECOVERED video_id={recovered_video_id}")
            return
        raise SystemExit(
            f"Upload reservation for run {run_id} is already present but no matching recent video was found. "
            "Stopping to prevent a duplicate; manual review is required."
        )

    existing_video_id = find_existing_video(run_id)
    if existing_video_id:
        completed = {
            "state": "uploaded",
            "run_id": run_id,
            "run_attempt": run_attempt,
            "commit_sha": commit_sha,
            "video_asset": VIDEO.name,
            "video_id": existing_video_id,
            "url": f"https://www.youtube.com/watch?v={existing_video_id}",
            "deduplicated_by": "recent_channel_video_run_marker",
            "privacy_status_requested": "public",
            "made_for_kids_requested": True,
            "category_id_requested": "1",
        }
        save_marker(marker_name, completed)
        verify_video(existing_video_id)
        Path("output/youtube-upload.json").write_text(json.dumps(completed, indent=2), encoding="utf-8")
        print(f"UPLOAD_ALREADY_ON_CHANNEL video_id={existing_video_id}")
        print(f"PUBLIC_URL=https://www.youtube.com/watch?v={existing_video_id}")
        return

    metadata_path = Path("output/video_metadata.json")
    if metadata_path.is_file():
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    else:
        raise SystemExit("Video metadata file is missing; refusing to publish without story metadata.")

    title = metadata["title"]
    description = metadata["description"] + f"\n\nBrightBaby workflow run: {run_id}\n#BrightBabyCartoons #KidsCartoons #Friendship #Sharing #Shorts"
    tags = metadata["tags"]

    # Reserve this run before calling YouTube. A retry will fail closed if the
    # upload may already have reached YouTube but the success marker was not saved.
    save_marker(marker_name, {
        "state": "uploading",
        "run_id": run_id,
        "run_attempt": run_attempt,
        "commit_sha": commit_sha,
        "video_asset": VIDEO.name,
    })

    credentials = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)

    request = youtube.videos().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": title,
                "description": description,
                "categoryId": "1",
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

    completed = {
        "state": "uploaded",
        "run_id": run_id,
        "run_attempt": run_attempt,
        "commit_sha": commit_sha,
        "video_asset": VIDEO.name,
        "video_id": video_id,
        "url": f"https://www.youtube.com/watch?v={video_id}",
        "title": title,
        "privacy_status_requested": "public",
        "made_for_kids_requested": True,
        "category_id_requested": "1",
    }
    save_marker(marker_name, completed)
    verify_video(video_id)
    Path("output/youtube-upload.json").write_text(json.dumps(completed, indent=2), encoding="utf-8")
    print(f"UPLOAD_SUCCESS video_id={video_id}")
    print(f"PUBLIC_URL=https://www.youtube.com/watch?v={video_id}")


if __name__ == "__main__":
    main()
