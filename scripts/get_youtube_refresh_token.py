#!/usr/bin/env python3
"""Run locally to authorize BrightBaby YouTube publishing and Analytics.

Keep client_secret.json and youtube_oauth_token.json private. Never commit either.
"""
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

def main():
    client_file = Path("client_secret.json")
    if not client_file.is_file():
        raise SystemExit("Place your downloaded Google OAuth client JSON beside this script as client_secret.json.")

    flow = InstalledAppFlow.from_client_secrets_file(str(client_file), scopes=SCOPES)
    credentials = flow.run_local_server(
        host="localhost",
        port=0,
        access_type="offline",
        prompt="consent",
    )
    if not credentials.refresh_token:
        raise SystemExit("Google did not return a refresh token. Revoke this app's access in your Google Account and authorize again.")

    Path("youtube_oauth_token.json").write_text(credentials.to_json(), encoding="utf-8")
    print("SUCCESS: youtube_oauth_token.json was created.")
    print("Keep it private. Do not paste it into chat or commit it to GitHub.")

if __name__ == "__main__":
    main()
