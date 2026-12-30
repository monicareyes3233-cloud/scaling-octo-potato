#!/usr/bin/env python3
"""Run locally to obtain a YouTube Analytics read-only refresh token.

Keep client_secret.json and the printed refresh token private. Do not commit either.
"""
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/yt-analytics.readonly"]

def main():
    flow = InstalledAppFlow.from_client_secrets_file(
        "client_secret.json",
        scopes=SCOPES,
    )
    credentials = flow.run_local_server(
        host="localhost",
        port=0,
        access_type="offline",
        prompt="consent",
    )
    if not credentials.refresh_token:
        raise SystemExit(
            "No refresh token was returned. Re-run after revoking this app's access "
            "from your Google Account permissions, then authorize again."
        )
    print("\nYOUR YOUTUBE_ANALYTICS_REFRESH_TOKEN (keep private):\n")
    print(credentials.refresh_token)

if __name__ == "__main__":
    main()
