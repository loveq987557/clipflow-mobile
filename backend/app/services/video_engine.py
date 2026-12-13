from __future__ import annotations

import json
import shutil
import subprocess
import threading
import uuid
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from app.config import OUTPUTS_DIR, TEMP_DIR, UPLOADS_DIR
from app.models.schemas import (
    AspectRatio,
    JobStatus,
    MediaItem,
    MediaType,
    RenderJobState,
    RenderRequest,
    StylePreset,
)
from app.services.assets import resolve_bgm_path
from app.services.tts_subtitle import generate_voice_and_segments, write_ass_subtitle

JOBS: Dict[str, RenderJobState] = {}
JOBS_LOCK = threading.Lock()

STYLE_FILTERS: Dict[StylePreset, Tuple[str, str]] = {
    # (video_filter, xfade_transition)
    StylePreset.cinematic: ("eq=contrast=1.10:saturation=0.92:brightness=-0.02,vignette=PI/5", "fade"),
    StylePreset.warm_vlog: ("eq=contrast=1.04:saturation=1.12:brightness=0.03,colorbalance=rs=0.06:gs=0.02:bs=-0.05", "smoothleft"),
    StylePreset.energetic: ("eq=contrast=1.14:saturation=1.28:brightness=0.02", "slideleft"),
    StylePreset.minimal: ("eq=contrast=1.06:saturation=0.45:brightness=0.02", "fadeblack"),
    StylePreset.cyber: ("eq=contrast=1.18:saturation=1.30,colorbalance=rs=0.05:gs=-0.04:bs=0.10", "wipeleft"),
}


def probe_media(path: Path) -> dict:
    """Return duration, width, height, and has_audio using ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(proc.stdout or "{}")
    duration = float(data.get("format", {}).get("duration", 0.0) or 0.0)
    width = None
    height = None
    has_audio = False
    for stream in data.get("streams", []):
        if stream.get("codec_type") == "video" and width is None:
            width = stream.get("width")
            height = stream.get("height")
        if stream.get("codec_type") == "audio":
            has_audio = True
    return {"duration": duration, "width": width, "height": height, "has_audio": has_audio}


LOW_MEM_X264_FAST = [
    "-threads",
    "2",
    "-c:v",
    "libx264",
    "-preset",
    "ultrafast",
    "-crf",
    "24",
    "-x264-params",
    "rc-lookahead=10:ref=1:bframes=0:threads=2",
]


def _run_ffmpeg(cmd: List[str], timeout_sec: int = 300) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec)
    if proc.returncode != 0:
        err_tail = (proc.stderr or "").strip()[-800:]
        raise RuntimeError(f"FFmpeg failed: {err_tail}")


def _escape_filter_path(path: Path) -> str:
    return str(path).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def _normalize_image_clip(
    src: Path,
    dst: Path,
    width: int,
    height: int,
    duration: float,
    fps: int = 24,
    zoom_in: bool = True,
) -> float:
    frames = max(12, int(round(duration * fps)))
    zoom_expr = (
        f"min(1.10,1+0.10*on/{frames})"
        if zoom_in
        else f"max(1.0,1.10-0.10*on/{frames})"
    )
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},"
        f"zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={width}x{height}:fps={fps},"
        f"format=yuv420p"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-threads",
        "2",
        "-loop",
        "1",
        "-t",
        f"{duration:.3f}",
        "-i",
        str(src),
        "-f",
        "lavfi",
        "-t",
        f"{duration:.3f}",
        "-i",
        "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-vf",
        vf,
        *LOW_MEM_X264_FAST,
        "-r",
        str(fps),
        "-c:a",
        "aac",
        "-ar",
        "44100",
        "-ac",
        "2",
        "-shortest",
        str(dst),
    ]
    _run_ffmpeg(cmd)
    return duration


def _normalize_video_clip(
    src: Path,
    dst: Path,
    width: int,
    height: int,
    fps: int = 24,
) -> float:
    info = probe_media(src)
    dur = min(120.0, max(0.5, info["duration"] or 3.0))
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},fps={fps},format=yuv420p"
    )
    if info["has_audio"]:
        cmd = [
            "ffmpeg",
            "-y",
            "-threads",
            "2",
            "-i",
            str(src),
            "-t",
            f"{dur:.3f}",
            "-vf",
            vf,
            *LOW_MEM_X264_FAST,
            "-c:a",
            "aac",
            "-ar",
            "44100",
            "-ac",
            "2",
            "-max_muxing_queue_size",
            "1024",
            str(dst),
        ]
    else:
        cmd = [
            "ffmpeg",
            "-y",
            "-threads",
            "2",
            "-i",
            str(src),
            "-f",
            "lavfi",
            "-t",
            f"{dur:.3f}",
            "-i",
            "anullsrc=channel_layout=stereo:sample_rate=44100",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-t",
            f"{dur:.3f}",
            "-vf",
            vf,
            *LOW_MEM_X264_FAST,
            "-c:a",
            "aac",
            "-ar",
            "44100",
            "-ac",
            "2",
            "-max_muxing_queue_size",
            "1024",
            "-shortest",
            str(dst),
        ]
    _run_ffmpeg(cmd)
    return probe_media(dst)["duration"] or dur


def _merge_clips_with_transitions(
    clips: List[Tuple[Path, float]],
    dst: Path,
    transition: str,
    trans_dur: float = 0.45,
) -> float:
    if len(clips) == 1:
        shutil.copyfile(clips[0][0], dst)
        return clips[0][1]

    # Ensure every clip is long enough for xfade; otherwise fall back to concat
    min_dur = min(d for _, d in clips)
    if min_dur <= trans_dur + 0.35:
        concat_list = dst.with_suffix(".txt")
        concat_list.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p, _ in clips), encoding="utf-8"
        )
        _run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_list),
                "-c",
                "copy",
                str(dst),
            ]
        )
        return sum(d for _, d in clips)

    inputs: List[str] = []
    for p, _ in clips:
        inputs.extend(["-i", str(p)])

    v_filters: List[str] = []
    a_filters: List[str] = []
    prev_v = "0:v"
    prev_a = "0:a"
    running_dur = clips[0][1]

    for i in range(1, len(clips)):
        offset = max(0.1, running_dur - trans_dur)
        out_v = f"v{i}"
        out_a = f"a{i}"
        v_filters.append(
            f"[{prev_v}][{i}:v]xfade=transition={transition}:duration={trans_dur:.2f}:offset={offset:.3f}[{out_v}]"
        )
        a_filters.append(f"[{prev_a}][{i}:a]acrossfade=d={trans_dur:.2f}[{out_a}]")
        prev_v = out_v
        prev_a = out_a
        running_dur = offset + clips[i][1]

    filter_complex = ";".join(v_filters + a_filters)
    cmd = [
        "ffmpeg",
        "-y",
        "-threads",
        "2",
        *inputs,
        "-filter_complex",
        filter_complex,
        "-map",
        f"[{prev_v}]",
        "-map",
        f"[{prev_a}]",
        *LOW_MEM_X264_FAST,
        "-c:a",
        "aac",
        "-ar",
        "44100",
        "-ac",
        "2",
        str(dst),
    ]
    _run_ffmpeg(cmd)
    return probe_media(dst)["duration"] or running_dur


def render_video_sync(
    job_id: str,
    req: RenderRequest,
    on_progress: Optional[Callable[[int, str], None]] = None,
) -> Tuple[Path, float]:
    def report(pct: int, stage: str) -> None:
        if on_progress:
            on_progress(pct, stage)

    work_dir = TEMP_DIR / job_id
    work_dir.mkdir(parents=True, exist_ok=True)
    width, height = req.aspect_ratio.resolution()
    style_vf, transition = STYLE_FILTERS.get(req.style, STYLE_FILTERS[StylePreset.cinematic])

    try:
        report(10, "正在正規化上傳的圖片與影片素材...")
        normalized: List[Tuple[Path, float]] = []
        for idx, item in enumerate(req.media_items):
            src = UPLOADS_DIR / item.filename
            if not src.exists():
                raise FileNotFoundError(f"找不到素材檔案：{item.filename}")
            norm_path = work_dir / f"clip_{idx:03d}.mp4"
            if item.media_type == MediaType.image:
                dur = _normalize_image_clip(
                    src, norm_path, width, height, item.duration, zoom_in=(idx % 2 == 0)
                )
            else:
                dur = _normalize_video_clip(src, norm_path, width, height)
            normalized.append((norm_path, dur))
            pct = 10 + int(25 * (idx + 1) / len(req.media_items))
            report(pct, f"已處理素材 {idx + 1}/{len(req.media_items)}")

        report(42, "正在套用轉場並串接畫面...")
        merged_path = work_dir / "merged.mp4"
        merged_dur = _merge_clips_with_transitions(normalized, merged_path, transition=transition)

        report(56, "正在產生旁白與繁體中文字幕...")
        voice_path = work_dir / "voice.mp3"
        max_chars = 14 if req.aspect_ratio == AspectRatio.portrait else 22
        tts_file, segments = generate_voice_and_segments(
            content=req.content,
            voice_cfg=req.voice,
            target_duration=merged_dur,
            output_mp3=voice_path,
            max_chars=max_chars,
        )

        # If TTS audio is longer than video, slow-loop/pad or keep video duration synced
        final_duration = merged_dur
        if tts_file and tts_file.exists():
            tts_dur = probe_media(tts_file)["duration"] or 0.0
            if tts_dur > final_duration + 0.2:
                # Loop merged video gently to cover full narration
                looped = work_dir / "merged_looped.mp4"
                _run_ffmpeg(
                    [
                        "ffmpeg",
                        "-y",
                        "-threads",
                        "2",
                        "-stream_loop",
                        "-1",
                        "-i",
                        str(merged_path),
                        "-t",
                        f"{tts_dur + 0.4:.3f}",
                        *LOW_MEM_X264_FAST,
                        "-c:a",
                        "aac",
                        str(looped),
                    ]
                )
                merged_path = looped
                final_duration = tts_dur + 0.4

        ass_path = work_dir / "subtitles.ass"
        has_text = bool(segments or (req.topic.strip() and req.subtitle.show_topic_card))
        if has_text:
            write_ass_subtitle(
                output_ass=ass_path,
                segments=segments,
                subtitle_cfg=req.subtitle,
                aspect_ratio=req.aspect_ratio,
                style_preset=req.style,
                topic=req.topic,
            )

        report(74, "正在套用影片風格濾鏡、背景音樂與字幕燒錄...")
        bgm_path = resolve_bgm_path(req.bgm_id)
        output_filename = f"clipflow_{job_id}.mp4"
        output_path = OUTPUTS_DIR / output_filename

        inputs: List[str] = ["-i", str(merged_path)]
        audio_streams: List[str] = []
        audio_filters: List[str] = []

        # Base clip audio (lower volume when narration or BGM is present)
        base_vol = 0.25 if (tts_file or bgm_path) else 1.0
        audio_filters.append(f"[0:a]volume={base_vol:.2f}[a_base]")
        audio_streams.append("[a_base]")
        next_idx = 1

        if tts_file and tts_file.exists():
            inputs.extend(["-i", str(tts_file)])
            audio_filters.append(f"[{next_idx}:a]volume=1.15[a_tts]")
            audio_streams.append("[a_tts]")
            next_idx += 1

        if bgm_path and bgm_path.exists() and req.bgm_volume > 0.0:
            inputs.extend(["-stream_loop", "-1", "-i", str(bgm_path)])
            fade_start = max(0.0, final_duration - 1.2)
            bgm_vol = req.bgm_volume * (0.65 if tts_file else 1.0)
            audio_filters.append(
                f"[{next_idx}:a]atrim=0:{final_duration:.3f},volume={bgm_vol:.3f},"
                f"afade=t=out:st={fade_start:.2f}:d=1.2[a_bgm]"
            )
            audio_streams.append("[a_bgm]")
            next_idx += 1

        if len(audio_streams) == 1:
            audio_filters.append(f"{audio_streams[0]}acopy[a_out]")
        else:
            audio_filters.append(
                f"{''.join(audio_streams)}amix=inputs={len(audio_streams)}:duration=first:dropout_transition=2,alimiter=limit=0.95[a_out]"
            )

        vf_parts = [style_vf]
        if has_text and ass_path.exists():
            vf_parts.append(f"ass='{_escape_filter_path(ass_path)}'")
        vf_chain = ",".join(vf_parts)

        filter_complex = f"[0:v]{vf_chain}[v_out];" + ";".join(audio_filters)
        cmd = [
            "ffmpeg",
            "-y",
            "-threads",
            "2",
            *inputs,
            "-filter_complex",
            filter_complex,
            "-map",
            "[v_out]",
            "-map",
            "[a_out]",
            "-t",
            f"{final_duration:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "superfast",
            "-crf",
            "23",
            "-x264-params",
            "rc-lookahead=10:ref=1:bframes=0:threads=2",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-ar",
            "44100",
            str(output_path),
        ]
        _run_ffmpeg(cmd)

        out_dur = probe_media(output_path)["duration"] or final_duration
        report(100, "自動剪輯完成！")
        return output_path, out_dur
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def start_render_job(req: RenderRequest) -> RenderJobState:
    job_id = uuid.uuid4().hex[:10]
    state = RenderJobState(
        job_id=job_id,
        status=JobStatus.queued,
        progress=2,
        stage="排隊準備中...",
    )
    with JOBS_LOCK:
        JOBS[job_id] = state

    def worker() -> None:
        def on_progress(pct: int, stage: str) -> None:
            with JOBS_LOCK:
                if job_id in JOBS:
                    JOBS[job_id].status = JobStatus.processing
                    JOBS[job_id].progress = pct
                    JOBS[job_id].stage = stage

        try:
            output_path, dur = render_video_sync(job_id, req, on_progress=on_progress)
            with JOBS_LOCK:
                JOBS[job_id] = RenderJobState(
                    job_id=job_id,
                    status=JobStatus.completed,
                    progress=100,
                    stage="自動剪輯完成！",
                    output_url=f"/media/outputs/{output_path.name}",
                    output_filename=output_path.name,
                    duration=round(dur, 2),
                )
        except Exception as exc:
            with JOBS_LOCK:
                JOBS[job_id] = RenderJobState(
                    job_id=job_id,
                    status=JobStatus.failed,
                    progress=0,
                    stage="剪輯失敗",
                    error=str(exc),
                )

    threading.Thread(target=worker, daemon=True).start()
    return state


def get_job_state(job_id: str) -> Optional[RenderJobState]:
    with JOBS_LOCK:
        return JOBS.get(job_id)
