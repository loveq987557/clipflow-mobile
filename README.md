# ClipFlow Mobile｜手機自動剪輯 & YouTube 上傳 PWA

專為手機單手操作設計的自動剪輯 App，整合 GitHub 開源影音工具生態（參考 `harry0703/MoneyPrinterTurbo`、`rany2/edge-tts`、`FFmpeg` 與 `googleapis/google-api-python-client`）。

## 主要功能
- **素材上傳與排序**：支援手機相簿多選上傳圖片與影片，調整順序與單張圖片停留秒數。
- **主題與內容**：自由選填影片主題（片頭標題卡）與文案內容，自由切換「純動態字幕」或「免費 Edge-TTS 台灣腔 AI 旁白 + 自動對齊字幕」。
- **字體與字幕大小**：內建多款繁體中文字體（思源黑體、思源宋體、等寬黑體、文泉驛正黑）、字幕大小滑桿（28–88px）、顏色、位置與即時手機預覽。
- **影片風格與背景音樂**：5 種調色＋轉場風格（電影質感、溫暖日常、活力快剪、極簡質感、賽博霓虹）、3 種畫面比例（`9:16 Shorts` / `16:9` / `1:1`），內建 4 首無版權配樂（支援試聽、音量調整與自訂上傳）。
- **YouTube Data API v3 上傳**：支援 OAuth 2.0 授權登入與斷點續傳上傳（自動帶入 `#Shorts` 標籤、標題、簡介、隱私狀態）。

---

## 雲端一鍵部署（手機直接以 HTTPS 開啟並加入主畫面）

本專案已內建多階段 `Dockerfile`（自動建置前端、安裝 `FFmpeg` 與繁體中文字體 `Noto CJK` / `文泉驛正黑`，並自動讀取環境變數 `PORT`）：

- **Zeabur / Railway / Render**：直接匯入此 GitHub 儲存庫，選擇 **Dockerfile** 部署即可，無需額外設定。
- 部署完成後，用手機瀏覽器開啟取得的 `https://...` 網址，即可在 iOS Safari「分享 → 加入主畫面」或 Android Chrome「安裝應用程式」當成原生 App 使用。

### Docker 本機執行

```bash
docker build -t clipflow-mobile .
docker run -p 8000:8000 clipflow-mobile
```

---

## 本機開發啟動方式

### 後端（FastAPI + FFmpeg）
```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 前端（React + Vite + Tailwind PWA）
```bash
cd frontend
npm install
npm run build
```

### 執行自動化測試
```bash
cd backend
PYTHONPATH=. .venv/bin/pytest -v
```

---

## YouTube 正式上傳設定（首次綁定）
1. 前往 [Google Cloud Console](https://console.cloud.google.com/) 建立專案並啟用 **YouTube Data API v3**。
2. 至「憑證」建立 **OAuth 2.0 用戶端 ID（網頁應用程式）**，並在「已授權的重新導向 URI」填入：
   - 雲端部署：`https://<你的網域>/api/youtube/callback`
   - 本機測試：`http://localhost:8000/api/youtube/callback`
3. 下載 `client_secret.json`，於 App 的「**輸出 YT**」分頁上傳並點擊 **Google 授權登入** 即可。
