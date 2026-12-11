from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage"
UPLOADS_DIR = STORAGE_DIR / "uploads"
OUTPUTS_DIR = STORAGE_DIR / "outputs"
BGM_DIR = STORAGE_DIR / "bgm"
TEMP_DIR = STORAGE_DIR / "temp"
YOUTUBE_CLIENT_SECRET_PATH = STORAGE_DIR / "youtube_client_secret.json"
YOUTUBE_TOKEN_PATH = STORAGE_DIR / "youtube_token.json"
FRONTEND_DIST_DIR = BASE_DIR.parent / "frontend" / "dist"

for d in (STORAGE_DIR, UPLOADS_DIR, OUTPUTS_DIR, BGM_DIR, TEMP_DIR):
    d.mkdir(parents=True, exist_ok=True)
