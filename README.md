# BrightBaby Cartoons — Free Production and Publishing

This repository produces original vertical cartoon shorts and publishes them to the connected BrightBaby Cartoons YouTube channel using GitHub Actions.

## Scheduled publishing

- Every Monday, Wednesday and Friday at 09:00 Africa/Nairobi.
- GitHub cron uses 06:00 UTC (Nairobi is UTC+3).
- Scheduled runs render a new original short, create a run-specific manifest, publish the MP4 and manifest to the public `brightbaby-latest` release, validate the public assets against the current run, and then upload to YouTube.
- YouTube uploads are requested as **Public**, **Made for Kids**, category **1 (Film & Animation)**.
- The workflow verifies the video through the YouTube Data API after upload.
- A per-run release marker and a scan of the channel's latest 50 uploads using an exact workflow-run marker prevent duplicate uploads. If a run stops after reserving an upload, the script checks the channel for a completed upload before failing closed.

## Manual testing

The `BrightBaby — Render and Publish a Short` workflow can be started manually from GitHub Actions. Manual runs do not publish by default. Select `publish_video=true` only when an explicit manual publishing test is intended.

## Release validation

Before YouTube upload, the workflow downloads both public release assets and checks that:
- `brightbaby_short.mp4` and `brightbaby-manifest.json` are publicly accessible;
- `run_id`, `run_attempt`, `commit_sha` and `video_asset` match the current successful workflow run;
- the MP4 SHA-256 matches the manifest.

After upload, the manifest is updated with the YouTube video ID and URL.

## Required GitHub Actions secrets

- `YOUTUBE_CLIENT_ID`
- `YOUTUBE_CLIENT_SECRET`
- `YOUTUBE_REFRESH_TOKEN`
- `YOUTUBE_API_KEY`

Keep all credentials in GitHub Actions secrets. Never paste tokens or client secrets into chat, source files, workflow logs, or public commits.

## Zero-budget guardrails

No paid APIs, subscriptions, ads, or paid GitHub services are configured. GitHub's free usage limits apply.
