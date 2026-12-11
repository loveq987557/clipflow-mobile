from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from app.models.schemas import AspectRatio, StylePreset, SubtitleConfig, SubtitlePosition, VoiceConfig, VoiceMode
from app.services.assets import get_font_by_id


@dataclass
class SubtitleSegment:
    start: float
    end: float
    text: str


def _hex_to_ass_color(hex_color: str, alpha: int = 0) -> str:
    """Convert #RRGGBB to ASS &HAABBGGRR format."""
    c = hex_color.lstrip("#")
    if len(c) != 6:
        c = "FFFFFF"
    r, g, b = c[0:2], c[2:4], c[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def _format_ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    cs = int(round((seconds - int(seconds)) * 100))
    if cs >= 100:
        secs += 1
        cs = 0
    return f"{hrs}:{mins:02d}:{secs:02d}.{cs:02d}"


def _escape_ass_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def split_script_to_lines(content: str, max_chars: int = 16) -> List[str]:
    """Split user content into clean, mobile-readable subtitle lines."""
    raw_chunks = [c.strip() for c in re.split(r"[\r\n]+|[。！？!?；;]+", content) if c.strip()]
    lines: List[str] = []
    for chunk in raw_chunks:
        # Also split long clauses on commas
        sub_parts = [p.strip() for p in re.split(r"[，,、]+", chunk) if p.strip()]
        buf = ""
        for part in sub_parts:
            if not buf:
                buf = part
            elif len(buf) + len(part) + 1 <= max_chars:
                buf = f"{buf}，{part}"
            else:
                lines.append(buf)
                buf = part
        if buf:
            # Wrap if a single unbroken chunk is still very long
            while len(buf) > max_chars + 4:
                lines.append(buf[:max_chars])
                buf = buf[max_chars:]
            if buf:
                lines.append(buf)
    return lines


def build_even_segments(content: str, total_duration: float, max_chars: int = 16) -> List[SubtitleSegment]:
    lines = split_script_to_lines(content, max_chars=max_chars)
    if not lines or total_duration <= 0:
        return []
    start_offset = 0.25
    usable = max(0.5, total_duration - 0.5)
    per_line = usable / len(lines)
    segments: List[SubtitleSegment] = []
    for idx, line in enumerate(lines):
        s = start_offset + idx * per_line
        e = min(total_duration - 0.1, s + per_line - 0.05)
        if e > s:
            segments.append(SubtitleSegment(start=s, end=e, text=line))
    return segments


async def _run_edge_tts(text: str, voice_name: str, rate: str, output_mp3: Path) -> List[SubtitleSegment]:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice_name, rate=rate)
    word_events: List[Tuple[float, float, str]] = []

    with open(output_mp3, "wb") as f:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype in ("WordBoundary", "SentenceBoundary"):
                offset_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                word_events.append((offset_s, offset_s + dur_s, chunk.get("text", "")))

    if not word_events:
        return []

    # Group words into readable subtitle segments (~12-16 chars)
    segments: List[SubtitleSegment] = []
    cur_text = ""
    cur_start = word_events[0][0]
    cur_end = word_events[0][1]

    for start, end, token in word_events:
        if len(cur_text) + len(token) > 15 and cur_text:
            segments.append(SubtitleSegment(start=cur_start, end=max(cur_end, start), text=cur_text.strip()))
            cur_text = token
            cur_start = start
            cur_end = end
        else:
            cur_text += token
            cur_end = end

    if cur_text.strip():
        segments.append(SubtitleSegment(start=cur_start, end=cur_end, text=cur_text.strip()))
    return segments


def generate_voice_and_segments(
    content: str,
    voice_cfg: VoiceConfig,
    target_duration: float,
    output_mp3: Path,
    max_chars: int = 16,
) -> Tuple[Optional[Path], List[SubtitleSegment]]:
    """Generate optional Edge-TTS audio and aligned subtitle segments."""
    clean_content = content.strip()
    if not clean_content:
        return None, []

    if voice_cfg.mode == VoiceMode.edge_tts:
        try:
            segments = asyncio.run(
                _run_edge_tts(clean_content, voice_cfg.voice_name, voice_cfg.rate, output_mp3)
            )
            if output_mp3.exists() and output_mp3.stat().st_size > 0:
                if not segments:
                    segments = build_even_segments(clean_content, target_duration, max_chars=max_chars)
                return output_mp3, segments
        except Exception:
            # Graceful fallback to subtitle-only if offline or edge-tts temporarily unavailable
            pass

    return None, build_even_segments(clean_content, target_duration, max_chars=max_chars)


def write_ass_subtitle(
    output_ass: Path,
    segments: List[SubtitleSegment],
    subtitle_cfg: SubtitleConfig,
    aspect_ratio: AspectRatio,
    style_preset: StylePreset,
    topic: str = "",
) -> Path:
    width, height = aspect_ratio.resolution()
    font = get_font_by_id(subtitle_cfg.font_id)

    # Alignment: 2=bottom-center, 5=middle-center, 8=top-center
    if subtitle_cfg.position == SubtitlePosition.top:
        alignment = 8
        margin_v = int(height * 0.12)
    elif subtitle_cfg.position == SubtitlePosition.center:
        alignment = 5
        margin_v = 20
    else:
        alignment = 2
        margin_v = int(height * 0.14)

    primary_color = _hex_to_ass_color(subtitle_cfg.text_color, alpha=0)
    outline_color = _hex_to_ass_color(subtitle_cfg.stroke_color, alpha=0)

    # Subtle style-specific enhancement
    border_style = 1
    back_color = "&H64000000"
    if style_preset == StylePreset.minimal:
        border_style = 3
        back_color = "&H88000000"
    elif style_preset == StylePreset.cyber and subtitle_cfg.stroke_color.lower() == "#000000":
        outline_color = _hex_to_ass_color("#A855F7", alpha=0)

    topic_size = min(96, int(subtitle_cfg.font_size * 1.28))

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 1
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font.family},{subtitle_cfg.font_size},{primary_color},&H000000FF,{outline_color},{back_color},-1,0,0,0,100,100,1,0,{border_style},{subtitle_cfg.stroke_width},2,{alignment},60,60,{margin_v},1
Style: TopicCard,{font.family},{topic_size},&H00FFFFFF,&H000000FF,&H00000000,&H99000000,-1,0,0,0,100,100,2,0,3,6,0,8,70,70,{int(height * 0.08)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: List[str] = []

    if topic.strip() and subtitle_cfg.show_topic_card:
        escaped_topic = _escape_ass_text(topic.strip())
        events.append(
            f"Dialogue: 1,0:00:00.10,0:00:02.80,TopicCard,,0,0,0,,{{\\fad(250,350)}}{escaped_topic}"
        )

    for seg in segments:
        s_ts = _format_ass_time(seg.start)
        e_ts = _format_ass_time(seg.end)
        escaped = _escape_ass_text(seg.text)
        events.append(f"Dialogue: 0,{s_ts},{e_ts},Default,,0,0,0,,{{\\fad(120,120)}}{escaped}")

    output_ass.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return output_ass
