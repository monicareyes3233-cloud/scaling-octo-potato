# BrightBaby Cartoons — Free Production Starter

This repository contains a zero-cost, cloud-run starter for producing original vertical cartoon shorts.

## What it does
- Runs on GitHub Actions (no local rendering needed).
- Creates an original 2D story short using Python, Pillow, FFmpeg and the free system voice `espeak-ng`.
- Saves the MP4 as a downloadable workflow artifact.
- Can also publish a versioned GitHub Release so the MP4 has a public URL.

## What it does not do yet
- It does not upload to YouTube automatically.
- It does not create AI-generated character art or studio-quality animation.
- It does not guarantee audience growth or monetization.

The first milestone is a successful cloud-rendered test video. After checking its quality, we can add the YouTube publishing bridge. Automatic YouTube publishing requires an authorized upload credential or a supported service endpoint; the existing YouTube connection alone does not provide GitHub Actions with that credential.

## Run
1. Open **Actions** in this repository.
2. Select **BrightBaby — Render a Short**.
3. Choose **Run workflow**.
4. Download the MP4 from the completed run's **Artifacts** section.

The workflow is scheduled once weekly as a production test. Change the schedule only after the first render is verified.

## Zero-budget guardrails
No paid APIs, subscriptions, ads, or paid GitHub services are configured. GitHub's free usage limits apply.
