# One-time setup (about 20 minutes)

Do this once and videos post themselves on the schedule in `data/queue.json`.

## 1. YouTube
Verify your phone at youtube.com/verify. Custom thumbnails need it.

## 2. Google Cloud
1. At console.cloud.google.com create a project called `perspicasity`.
2. **APIs & Services > Library**: enable **YouTube Data API v3** and **YouTube Analytics API**.
3. **OAuth consent screen**: choose External, fill in the app name and your email.
4. Under **Audience**, press **Publish app** so it says **In production**. Leave it on "Testing" and the login stops working after 7 days. You do not need to submit it for verification for your own channel.
5. **Credentials > Create credentials > OAuth client ID > Desktop app**. Download the JSON file. Keep it off GitHub.

## 3. Log in once, on your own computer
```bash
pip install google-auth-oauthlib
```
```bash
python authorize.py client_secret.json
```
`authorize.py` is in `tools/`. Pick the Perspicasity channel. Google warns that the app is unverified; it is your own app, so choose Advanced, then continue. It prints three values.

## 4. GitHub
1. Repository **Settings > Secrets and variables > Actions**: add `YT_CLIENT_ID`, `YT_CLIENT_SECRET` and `YT_REFRESH_TOKEN`. Never paste them in a chat or a file.
2. The workflow only runs on its schedule once it is on the `main` branch, so merge this work into `main`.
3. Recommended: make the repository private. Watch-time numbers are only saved to it when it is.

## 5. Test
**Actions > Perspicasity publisher > Run workflow**. Uploads appear in YouTube Studio as *Scheduled*, up to 48 hours before they go public. To stop one, change its schedule in Studio.
