from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import List

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.config import BGM_DIR, FRONTEND_DIST_DIR, OUTPUTS_DIR, STORAGE_DIR, UPLOADS_DIR
from app.models.schemas import (
    BgmOption,
    FontOption,
    MediaItem,
    MediaType,
    RenderJobState,
    RenderRequest,
    StyleOption,
    YouTubeStatusResponse,
    YouTubeUploadRequest,
    YouTubeUploadResponse,
)
from app.services.assets import VOICE_CATALOG, ensure_builtin_bgm, get_bgm_list, get_fonts, get_styles
from app.services.video_engine import get_job_state, probe_media, start_render_job
from app.services.youtube_uploader import (
    create_auth_url,
    disconnect_youtube,
    get_youtube_status,
    handle_oauth_callback,
    save_client_secret,
    upload_video_to_youtube,
)

ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
ALLOWED_VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}
ALLOWED_AUDIO_EXTS = {".mp3", ".m4a", ".wav", ".aac"}

app = FastAPI(title="ClipFlow Mobile API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    ensure_builtin_bgm()


app.mount("/media", StaticFiles(directory=str(STORAGE_DIR)), name="media")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "ClipFlow Mobile"}


@app.get("/api/assets/fonts", response_model=List[FontOption])
def list_fonts() -> List[FontOption]:
    return get_fonts()


@app.get("/api/assets/styles", response_model=List[StyleOption])
def list_styles() -> List[StyleOption]:
    return get_styles()


@app.get("/api/assets/voices")
def list_voices() -> list:
    return VOICE_CATALOG


@app.get("/api/assets/bgm", response_model=List[BgmOption])
def list_bgm() -> List[BgmOption]:
    return get_bgm_list()


@app.post("/api/assets/bgm/upload", response_model=BgmOption)
async def upload_bgm(file: UploadFile = File(...)) -> BgmOption:
    ext = Path(file.filename or "audio.mp3").suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTS:
        raise HTTPException(status_code=400, detail="僅支援 MP3、M4A、WAV、AAC 音訊格式")
    safe_stem = f"custom_{uuid.uuid4().hex[:8]}"
    target = BGM_DIR / f"{safe_stem}{ext}"
    with open(target, "wb") as out:
        shutil.copyfileobj(file.file, out)
    return BgmOption(
        id=safe_stem,
        label=Path(file.filename or safe_stem).stem[:24],
        mood="自訂上傳音樂",
        url=f"/media/bgm/{target.name}",
        is_custom=True,
    )


@app.post("/api/media/upload", response_model=List[MediaItem])
async def upload_media(files: List[UploadFile] = File(...)) -> List[MediaItem]:
    uploaded: List[MediaItem] = []
    for file in files:
        ext = Path(file.filename or "").suffix.lower()
        if ext in ALLOWED_IMAGE_EXTS:
            mtype = MediaType.image
        elif ext in ALLOWED_VIDEO_EXTS:
            mtype = MediaType.video
        else:
            raise HTTPException(
                status_code=400,
                detail=f"不支援的檔案格式：{file.filename}（支援圖片 JPG/PNG/WebP 與影片 MP4/MOV/WebM）",
            )

        item_id = uuid.uuid4().hex[:10]
        stored_name = f"{item_id}{ext}"
        target = UPLOADS_DIR / stored_name
        with open(target, "wb") as out:
            shutil.copyfileobj(file.file, out)

        duration = 3.0
        width = None
        height = None
        try:
            info = probe_media(target)
            width = info.get("width")
            height = info.get("height")
            if mtype == MediaType.video and info.get("duration", 0) > 0:
                duration = round(min(60.0, max(0.5, float(info["duration"]))), 2)
        except Exception:
            pass

        uploaded.append(
            MediaItem(
                id=item_id,
                filename=stored_name,
                media_type=mtype,
                url=f"/media/uploads/{stored_name}",
                duration=duration,
                width=width,
                height=height,
            )
        )
    return uploaded


@app.post("/api/jobs/render", response_model=RenderJobState)
def create_render_job(req: RenderRequest) -> RenderJobState:
    return start_render_job(req)


@app.get("/api/jobs/{job_id}", response_model=RenderJobState)
def read_job_state(job_id: str) -> RenderJobState:
    state = get_job_state(job_id)
    if not state:
        raise HTTPException(status_code=404, detail="找不到剪輯任務")
    return state


def _youtube_redirect_uri(request: Request) -> str:
    base = str(request.base_url).rstrip("/")
    return f"{base}/api/youtube/callback"


@app.get("/api/youtube/status", response_model=YouTubeStatusResponse)
def youtube_status(request: Request) -> YouTubeStatusResponse:
    return get_youtube_status(_youtube_redirect_uri(request))


@app.post("/api/youtube/client-secret")
async def upload_youtube_secret(file: UploadFile = File(...)) -> dict:
    raw = await file.read()
    try:
        save_client_secret(raw)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"ok": True, "message": "已儲存 Google OAuth client_secret.json"}


@app.get("/api/youtube/auth-url")
def youtube_auth_url(request: Request) -> dict:
    try:
        url, state = create_auth_url(_youtube_redirect_uri(request))
        return {"auth_url": url, "state": state}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/youtube/callback", response_class=HTMLResponse)
def youtube_callback(request: Request, code: str = "", state: str = "", error: str = "") -> str:
    if error:
        return f"<html><body style='font-family:sans-serif;padding:24px;'><h3>授權取消或失敗：{error}</h3><p>請關閉此視窗並返回 ClipFlow Mobile。</p></body></html>"
    try:
        handle_oauth_callback(code, state, _youtube_redirect_uri(request))
    except Exception as exc:
        return f"<html><body style='font-family:sans-serif;padding:24px;'><h3>授權發生錯誤</h3><p>{exc}</p></body></html>"
    return """
    <html>
      <body style="background:#09090b;color:#fff;font-family:sans-serif;text-align:center;padding:48px 20px;">
        <h2>✅ YouTube 帳號綁定成功！</h2>
        <p style="color:#a1a1aa;">你可以關閉此分頁，返回 ClipFlow Mobile 繼續上傳影片。</p>
        <script>setTimeout(() => { window.location.href = '/'; }, 1200);</script>
      </body>
    </html>
    """


@app.post("/api/youtube/disconnect")
def youtube_disconnect() -> dict:
    disconnect_youtube()
    return {"ok": True}


@app.post("/api/youtube/upload", response_model=YouTubeUploadResponse)
def youtube_upload(req: YouTubeUploadRequest) -> YouTubeUploadResponse:
    try:
        return upload_video_to_youtube(req)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"YouTube 上傳失敗：{exc}")


# Serve built Mobile PWA frontend if present
if FRONTEND_DIST_DIR.exists():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        candidate = FRONTEND_DIST_DIR / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))
