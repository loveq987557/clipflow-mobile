from __future__ import annotations

import io
import time
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.config import OUTPUTS_DIR
from app.main import app
from app.models.schemas import AspectRatio, StylePreset, SubtitleConfig, SubtitlePosition
from app.services.tts_subtitle import build_even_segments, write_ass_subtitle
from app.services.video_engine import probe_media

client = TestClient(app)


def _make_sample_png(color: tuple[int, int, int], text: str) -> bytes:
    img = Image.new("RGB", (720, 1280), color=color)
    draw = ImageDraw.Draw(img)
    draw.rectangle([80, 200, 640, 1080], outline=(255, 255, 255), width=8)
    draw.text((160, 580), text, fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_assets_and_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    fonts = client.get("/api/assets/fonts").json()
    assert len(fonts) >= 4
    assert any(f["id"] == "noto_sans_tc" for f in fonts)

    styles = client.get("/api/assets/styles").json()
    assert len(styles) == 5

    bgm = client.get("/api/assets/bgm").json()
    assert len(bgm) >= 4


def test_ass_subtitle_traditional_chinese(tmp_path: Path):
    content = "週末台北咖啡廳探店！這間藏在巷弄裡的手沖咖啡超好喝，陽光灑進來非常療癒。"
    segs = build_even_segments(content, total_duration=6.0, max_chars=14)
    assert len(segs) >= 2

    ass_file = tmp_path / "test.ass"
    cfg = SubtitleConfig(
        font_id="noto_serif_tc",
        font_size=64,
        text_color="#FDE047",
        stroke_color="#000000",
        position=SubtitlePosition.bottom,
        show_topic_card=True,
    )
    write_ass_subtitle(
        output_ass=ass_file,
        segments=segs,
        subtitle_cfg=cfg,
        aspect_ratio=AspectRatio.portrait,
        style_preset=StylePreset.warm_vlog,
        topic="台北咖啡廳推薦",
    )
    text = ass_file.read_text(encoding="utf-8")
    assert "Noto Serif CJK TC,64" in text
    assert "台北咖啡廳推薦" in text
    assert "週末台北咖啡廳探店" in text


def test_end_to_end_upload_render_and_simulated_youtube():
    img1 = _make_sample_png((45, 30, 85), "SCENE 1")
    img2 = _make_sample_png((20, 75, 90), "SCENE 2")

    up = client.post(
        "/api/media/upload",
        files=[
            ("files", ("scene1.png", img1, "image/png")),
            ("files", ("scene2.png", img2, "image/png")),
        ],
    )
    assert up.status_code == 200, up.text
    items = up.json()
    assert len(items) == 2
    items[0]["duration"] = 2.0
    items[1]["duration"] = 2.0

    render_resp = client.post(
        "/api/jobs/render",
        json={
            "media_items": items,
            "topic": "手機自動剪輯測試",
            "content": "這是第一句繁體中文字幕。這是第二句測試轉場與背景音樂。",
            "subtitle": {
                "font_id": "noto_sans_tc",
                "font_size": 58,
                "text_color": "#FFFFFF",
                "stroke_color": "#000000",
                "stroke_width": 3.0,
                "position": "bottom",
                "show_topic_card": True,
            },
            "voice": {
                "mode": "subtitle_only",
                "voice_name": "zh-TW-HsiaoChenNeural",
                "rate": "+0%",
            },
            "bgm_id": "warm_lofi",
            "bgm_volume": 0.3,
            "style": "warm_vlog",
            "aspect_ratio": "9:16",
        },
    )
    assert render_resp.status_code == 200, render_resp.text
    job_id = render_resp.json()["job_id"]

    # Poll until finished
    state = None
    for _ in range(90):
        poll = client.get(f"/api/jobs/{job_id}")
        assert poll.status_code == 200
        state = poll.json()
        if state["status"] in ("completed", "failed"):
            break
        time.sleep(0.5)

    assert state is not None
    assert state["status"] == "completed", f"Render failed: {state.get('error')}"
    out_file = OUTPUTS_DIR / state["output_filename"]
    assert out_file.exists()

    info = probe_media(out_file)
    assert info["width"] == 1080
    assert info["height"] == 1920
    assert info["has_audio"] is True
    assert info["duration"] >= 2.5

    # Verify YouTube simulated upload
    yt_resp = client.post(
        "/api/youtube/upload",
        json={
            "job_id": job_id,
            "title": "測試 Shorts 自動上傳",
            "description": "使用 ClipFlow Mobile 測試",
            "tags": ["Shorts", "測試"],
            "privacy_status": "private",
            "is_short": True,
            "simulate": True,
        },
    )
    assert yt_resp.status_code == 200, yt_resp.text
    yt_data = yt_resp.json()
    assert yt_data["status"] == "simulated"
    assert "youtube.com/shorts/" in yt_data["watch_url"]
