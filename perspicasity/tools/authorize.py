"""Run ONCE on your own computer to let the publisher post to your channel. See SETUP.md.

  pip install google-auth-oauthlib
  python authorize.py client_secret.json
"""
import sys
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl", "https://www.googleapis.com/auth/yt-analytics.readonly"]
c = InstalledAppFlow.from_client_secrets_file(sys.argv[1], SCOPES).run_local_server(port=0, access_type="offline", prompt="consent")
print("\nAdd these three as GitHub repository secrets. Do not paste them anywhere else.\n")
print("YT_CLIENT_ID     ", c.client_id); print("YT_CLIENT_SECRET ", c.client_secret); print("YT_REFRESH_TOKEN ", c.refresh_token)
