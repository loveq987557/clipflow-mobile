from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Dict, Optional, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from app.config import OUTPUTS_DIR, YOUTUBE_CLIENT_SECRET_PATH, YOUTUBE_TOKEN_PATH
from app.models.schemas import YouTubeStatusResponse, YouTubeUploadRequest, YouTubeUploadResponse

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

_OAUTH_STATES: Dict[str, str] = {}


def save_client_secret(raw_bytes: bytes) -> None:
    parsed = json.loads(raw_bytes.decode("utf-8"))
    if "web" not in parsed and "installed" not in parsed:
        raise ValueError("無效的 Google OAuth JSON 檔（需包含 web 或 installed 設定）")
    YOUTUBE_CLIENT_SECRET_PATH.write_bytes(raw_bytes)


def _load_credentials() -> Optional[Credentials]:
    if not YOUTUBE_TOKEN_PATH.exists():
        return None
    try:
        creds = Credentials.from_authorized_user_file(str(YOUTUBE_TOKEN_PATH), YOUTUBE_SCOPES)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            YOUTUBE_TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
        if creds and creds.valid:
            return creds
    except Exception:
        return None
    return None


def get_youtube_status(redirect_uri: str) -> YouTubeStatusResponse:
    has_secret = YOUTUBE_CLIENT_SECRET_PATH.exists()
    creds = _load_credentials()
    channel_title: Optional[str] = None

    if creds:
        try:
            youtube = build("youtube", "v3", credentials=creds)
            resp = youtube.channels().list(part="snippet", mine=True).execute()
            items = resp.get("items", [])
            if items:
                channel_title = items[0]["snippet"].get("title")
        except Exception:
            pass

    return YouTubeStatusResponse(
        has_client_secret=has_secret,
        authenticated=creds is not None,
        channel_title=channel_title,
        redirect_uri=redirect_uri,
    )


def create_auth_url(redirect_uri: str) -> Tuple[str, str]:
    if not YOUTUBE_CLIENT_SECRET_PATH.exists():
        raise FileNotFoundError("尚未上傳 Google Cloud OAuth client_secret.json")

    flow = Flow.from_client_secrets_file(
        str(YOUTUBE_CLIENT_SECRET_PATH),
        scopes=YOUTUBE_SCOPES,
        redirect_uri=redirect_uri,
    )
    auth_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    _OAUTH_STATES[state] = redirect_uri
    return auth_url, state


def handle_oauth_callback(code: str, state: str, fallback_redirect_uri: str) -> None:
    if not YOUTUBE_CLIENT_SECRET_PATH.exists():
        raise FileNotFoundError("尚未上傳 Google Cloud OAuth client_secret.json")
    redirect_uri = _OAUTH_STATES.pop(state, fallback_redirect_uri)
    flow = Flow.from_client_secrets_file(
        str(YOUTUBE_CLIENT_SECRET_PATH),
        scopes=YOUTUBE_SCOPES,
        state=state,
        redirect_uri=redirect_uri,
    )
    flow.fetch_token(code=code)
    creds = flow.credentials
    YOUTUBE_TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")


def disconnect_youtube() -> None:
    YOUTUBE_TOKEN_PATH.unlink(missing_ok=True)


def upload_video_to_youtube(req: YouTubeUploadRequest) -> YouTubeUploadResponse:
    video_path: Path = OUTPUTS_DIR / f"clipflow_{req.job_id}.mp4"
    if not video_path.exists():
        raise FileNotFoundError(f"找不到已剪輯的影片檔：{video_path.name}")

    final_title = req.title.strip()
    final_desc = req.description.strip()
    tags = [t.strip().lstrip("#") for t in req.tags if t.strip()]

    if req.is_short:
        if "#shorts" not in final_title.lower() and "#shorts" not in final_desc.lower():
            final_desc = (final_desc + "\n\n#Shorts").strip()
        if not any(t.lower() == "shorts" for t in tags):
            tags.append("Shorts")

    if req.simulate:
        fake_id = f"SIM_{uuid.uuid4().hex[:8]}"
        watch_url = (
            f"https://www.youtube.com/shorts/{fake_id}"
            if req.is_short
            else f"https://www.youtube.com/watch?v={fake_id}"
        )
        return YouTubeUploadResponse(
            status="simulated",
            video_id=fake_id,
            watch_url=watch_url,
            title=final_title,
            privacy_status=req.privacy_status,
            message="已完成模擬上傳驗證（綁定 Google OAuth 憑證後即可正式發布至你的 YouTube 頻道）",
        )

    creds = _load_credentials()
    if not creds:
        raise PermissionError("尚未登入 YouTube 帳號，請先完成 OAuth 授權")

    youtube = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": final_title,
            "description": final_desc,
            "tags": tags,
            "categoryId": "22",  # People & Blogs
        },
        "status": {
            "privacyStatus": req.privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        chunksize=4 * 1024 * 1024,
        resumable=True,
    )
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()

    video_id = response["id"]
    watch_url = (
        f"https://www.youtube.com/shorts/{video_id}"
        if req.is_short
        else f"https://www.youtube.com/watch?v={video_id}"
    )
    return YouTubeUploadResponse(
        status="uploaded",
        video_id=video_id,
        watch_url=watch_url,
        title=final_title,
        privacy_status=req.privacy_status,
        message="影片已成功上傳至 YouTube！",
    )
