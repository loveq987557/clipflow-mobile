from __future__ import annotations

import math
import struct
import subprocess
import wave
from pathlib import Path
from typing import Dict, List, Optional

from app.config import BGM_DIR
from app.models.schemas import BgmOption, FontOption, StyleOption, StylePreset

FONT_CATALOG: List[FontOption] = [
    FontOption(
        id="noto_sans_tc",
        label="思源黑體（現代清晰）",
        family="Noto Sans CJK TC",
        css_family="'Noto Sans TC', 'Noto Sans CJK TC', sans-serif",
    ),
    FontOption(
        id="noto_serif_tc",
        label="思源宋體（質感文藝）",
        family="Noto Serif CJK TC",
        css_family="'Noto Serif TC', 'Noto Serif CJK TC', serif",
    ),
    FontOption(
        id="noto_mono_tc",
        label="等寬黑體（科技潮流）",
        family="Noto Sans Mono CJK TC",
        css_family="'Noto Sans Mono CJK TC', monospace",
    ),
    FontOption(
        id="wqy_zenhei",
        label="文泉驛正黑（圓潤活潑）",
        family="WenQuanYi Zen Hei Sharp",
        css_family="'WenQuanYi Zen Hei Sharp', sans-serif",
    ),
]

STYLE_CATALOG: List[StyleOption] = [
    StyleOption(
        id=StylePreset.cinematic,
        label="電影質感",
        subtitle="高對比微暗角・柔和淡入淡出",
        badge="CINEMA",
        accent="#f59e0b",
        transition="fade",
    ),
    StyleOption(
        id=StylePreset.warm_vlog,
        label="溫暖日常",
        subtitle="暖色提亮・自然 Vlog 氛圍",
        badge="VLOG",
        accent="#fb7185",
        transition="smoothleft",
    ),
    StyleOption(
        id=StylePreset.energetic,
        label="活力快剪",
        subtitle="高飽和鮮豔・節奏感滑動轉場",
        badge="SHORTS",
        accent="#10b981",
        transition="slideleft",
    ),
    StyleOption(
        id=StylePreset.minimal,
        label="極簡質感",
        subtitle="低飽和冷調・簡潔高級視覺",
        badge="MINIMAL",
        accent="#94a3b8",
        transition="fadeblack",
    ),
    StyleOption(
        id=StylePreset.cyber,
        label="賽博霓虹",
        subtitle="冷紫對比・前衛短影音風格",
        badge="CYBER",
        accent="#a855f7",
        transition="wipeleft",
    ),
]

VOICE_CATALOG = [
    {"id": "zh-TW-HsiaoChenNeural", "label": "曉臻（台灣溫柔女聲）"},
    {"id": "zh-TW-YunJheNeural", "label": "雲哲（台灣自然男聲）"},
    {"id": "zh-TW-HsiaoYuNeural", "label": "曉雨（台灣活潑女聲）"},
    {"id": "zh-CN-XiaoxiaoNeural", "label": "曉曉（親切女聲）"},
]

BUILTIN_BGM_SPECS = [
    {
        "id": "warm_lofi",
        "label": "午後微風 Lo-Fi",
        "mood": "輕鬆日常・Vlog",
        "chords": [
            (261.63, 329.63, 392.00, 493.88),  # Cmaj7
            (220.00, 261.63, 329.63, 392.00),  # Am7
            (174.61, 220.00, 261.63, 329.63),  # Fmaj7
            (196.00, 246.94, 293.66, 392.00),  # G6
        ],
        "tempo": 82,
        "wave_type": "soft",
    },
    {
        "id": "upbeat_pop",
        "label": "輕快節奏 Pop",
        "mood": "活力短片・開箱",
        "chords": [
            (293.66, 369.99, 440.00, 587.33),  # D
            (220.00, 277.18, 329.63, 440.00),  # A
            (246.94, 293.66, 369.99, 493.88),  # Bm
            (196.00, 246.94, 293.66, 392.00),  # G
        ],
        "tempo": 116,
        "wave_type": "bright",
    },
    {
        "id": "cinematic_ambient",
        "label": "電影氛圍鋼琴",
        "mood": "故事感・旅行紀錄",
        "chords": [
            (220.00, 261.63, 329.63, 440.00),  # Am
            (174.61, 220.00, 261.63, 349.23),  # F
            (261.63, 329.63, 392.00, 523.25),  # C
            (196.00, 246.94, 293.66, 392.00),  # G
        ],
        "tempo": 72,
        "wave_type": "pad",
    },
    {
        "id": "cyber_pulse",
        "label": "霓虹電子節拍",
        "mood": "科技・潮流剪輯",
        "chords": [
            (164.81, 246.94, 329.63, 392.00),  # Em7
            (130.81, 196.00, 261.63, 329.63),  # C
            (146.83, 220.00, 293.66, 369.99),  # D
            (123.47, 185.00, 246.94, 329.63),  # Bm
        ],
        "tempo": 124,
        "wave_type": "synth",
    },
]


def _synthesize_bgm_track(target_mp3: Path, chords: list, tempo: int, wave_type: str) -> None:
    """Generate a pleasant, seamless 16-second royalty-free BGM loop."""
    sample_rate = 44100
    beats_per_chord = 4
    sec_per_beat = 60.0 / tempo
    chord_dur = beats_per_chord * sec_per_beat
    total_dur = chord_dur * len(chords)
    total_samples = int(total_dur * sample_rate)

    wav_path = target_mp3.with_suffix(".wav")
    frames = bytearray()

    for i in range(total_samples):
        t = i / sample_rate
        chord_idx = int(t // chord_dur) % len(chords)
        local_t = t % chord_dur
        beat_phase = (t % sec_per_beat) / sec_per_beat
        chord = chords[chord_idx]

        # Smooth chord envelope
        attack = min(1.0, local_t / 0.08)
        release = min(1.0, (chord_dur - local_t) / 0.15)
        env = attack * release

        val = 0.0
        for idx, freq in enumerate(chord):
            if wave_type == "soft":
                val += 0.20 * math.sin(2 * math.pi * freq * t)
                val += 0.05 * math.sin(2 * math.pi * freq * 2 * t) * math.exp(-local_t * 1.5)
            elif wave_type == "bright":
                arp_gate = 1.0 if int(local_t / (sec_per_beat / 2)) % len(chord) == idx else 0.35
                val += 0.18 * arp_gate * math.sin(2 * math.pi * freq * t)
                val += 0.06 * math.sin(2 * math.pi * freq * 2 * t)
            elif wave_type == "pad":
                lfo = 0.85 + 0.15 * math.sin(2 * math.pi * 0.5 * t)
                val += 0.18 * lfo * math.sin(2 * math.pi * freq * t)
                val += 0.08 * math.sin(2 * math.pi * (freq * 0.5) * t)
            else:  # synth
                pulse = 0.65 + 0.35 * (1.0 - beat_phase)
                val += 0.16 * pulse * math.sin(2 * math.pi * freq * t)
                val += 0.07 * math.sin(2 * math.pi * freq * 1.5 * t)

        # Gentle kick pulse on downbeat for upbeat/cyber
        if wave_type in ("bright", "synth") and beat_phase < 0.12:
            kick_freq = 110.0 * math.exp(-beat_phase * 25.0) + 42.0
            val += 0.25 * math.sin(2 * math.pi * kick_freq * beat_phase) * (1.0 - beat_phase / 0.12)

        sample = max(-0.9, min(0.9, val * env * 0.75))
        frames.extend(struct.pack("<h", int(sample * 32767)))

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))

    subprocess.run(
        ["ffmpeg", "-y", "-i", str(wav_path), "-b:a", "128k", str(target_mp3)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    wav_path.unlink(missing_ok=True)


def ensure_builtin_bgm() -> None:
    for spec in BUILTIN_BGM_SPECS:
        target = BGM_DIR / f"{spec['id']}.mp3"
        if not target.exists():
            try:
                _synthesize_bgm_track(target, spec["chords"], spec["tempo"], spec["wave_type"])
            except Exception:
                # Non-fatal if ffmpeg not yet available during import
                pass


def get_fonts() -> List[FontOption]:
    return FONT_CATALOG


def get_font_by_id(font_id: str) -> FontOption:
    for f in FONT_CATALOG:
        if f.id == font_id:
            return f
    return FONT_CATALOG[0]


def get_styles() -> List[StyleOption]:
    return STYLE_CATALOG


def get_bgm_list() -> List[BgmOption]:
    ensure_builtin_bgm()
    builtin_map: Dict[str, dict] = {s["id"]: s for s in BUILTIN_BGM_SPECS}
    items: List[BgmOption] = []

    for spec in BUILTIN_BGM_SPECS:
        p = BGM_DIR / f"{spec['id']}.mp3"
        if p.exists():
            items.append(
                BgmOption(
                    id=spec["id"],
                    label=spec["label"],
                    mood=spec["mood"],
                    url=f"/media/bgm/{p.name}",
                    is_custom=False,
                )
            )

    for p in sorted(BGM_DIR.iterdir()):
        if p.suffix.lower() in {".mp3", ".m4a", ".wav", ".aac"} and p.stem not in builtin_map:
            items.append(
                BgmOption(
                    id=p.stem,
                    label=p.stem.replace("_", " "),
                    mood="自訂上傳音樂",
                    url=f"/media/bgm/{p.name}",
                    is_custom=True,
                )
            )
    return items


def resolve_bgm_path(bgm_id: Optional[str]) -> Optional[Path]:
    if not bgm_id or bgm_id == "none":
        return None
    ensure_builtin_bgm()
    for ext in (".mp3", ".m4a", ".wav", ".aac"):
        candidate = BGM_DIR / f"{bgm_id}{ext}"
        if candidate.exists():
            return candidate
    return None
