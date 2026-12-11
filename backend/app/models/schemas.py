from __future__ import annotations

from enum import Enum
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class MediaType(str, Enum):
    image = "image"
    video = "video"


class AspectRatio(str, Enum):
    portrait = "9:16"
    landscape = "16:9"
    square = "1:1"

    def resolution(self) -> tuple[int, int]:
        if self == AspectRatio.portrait:
            return (1080, 1920)
        if self == AspectRatio.landscape:
            return (1920, 1080)
        return (1080, 1080)


class StylePreset(str, Enum):
    cinematic = "cinematic"
    warm_vlog = "warm_vlog"
    energetic = "energetic"
    minimal = "minimal"
    cyber = "cyber"


class SubtitlePosition(str, Enum):
    bottom = "bottom"
    center = "center"
    top = "top"


class VoiceMode(str, Enum):
    subtitle_only = "subtitle_only"
    edge_tts = "edge_tts"


class MediaItem(BaseModel):
    id: str
    filename: str
    media_type: MediaType
    url: str
    duration: float = Field(default=3.0, ge=0.5, le=60.0)
    width: Optional[int] = None
    height: Optional[int] = None


class SubtitleConfig(BaseModel):
    font_id: str = Field(default="noto_sans_tc")
    font_size: int = Field(default=54, ge=24, le=96)
    text_color: str = Field(default="#FFFFFF", pattern=r"^#[0-9A-Fa-f]{6}$")
    stroke_color: str = Field(default="#000000", pattern=r"^#[0-9A-Fa-f]{6}$")
    stroke_width: float = Field(default=3.0, ge=0.0, le=8.0)
    position: SubtitlePosition = SubtitlePosition.bottom
    show_topic_card: bool = True


class VoiceConfig(BaseModel):
    mode: VoiceMode = VoiceMode.subtitle_only
    voice_name: str = Field(default="zh-TW-HsiaoChenNeural")
    rate: str = Field(default="+0%")


class RenderRequest(BaseModel):
    media_items: List[MediaItem] = Field(..., min_length=1)
    topic: str = Field(default="", max_length=120)
    content: str = Field(default="", max_length=4000)
    subtitle: SubtitleConfig = Field(default_factory=SubtitleConfig)
    voice: VoiceConfig = Field(default_factory=VoiceConfig)
    bgm_id: Optional[str] = Field(default="warm_lofi")
    bgm_volume: float = Field(default=0.28, ge=0.0, le=1.0)
    style: StylePreset = StylePreset.cinematic
    aspect_ratio: AspectRatio = AspectRatio.portrait


class JobStatus(str, Enum):
    queued = "queued"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class RenderJobState(BaseModel):
    job_id: str
    status: JobStatus
    progress: int = Field(default=0, ge=0, le=100)
    stage: str = ""
    output_url: Optional[str] = None
    output_filename: Optional[str] = None
    duration: Optional[float] = None
    error: Optional[str] = None


class FontOption(BaseModel):
    id: str
    label: str
    family: str
    css_family: str
    sample: str = "繁體中文剪輯字幕預覽 123"


class BgmOption(BaseModel):
    id: str
    label: str
    mood: str
    url: str
    is_custom: bool = False


class StyleOption(BaseModel):
    id: StylePreset
    label: str
    subtitle: str
    badge: str
    accent: str
    transition: str


class YouTubeStatusResponse(BaseModel):
    has_client_secret: bool
    authenticated: bool
    channel_title: Optional[str] = None
    redirect_uri: str


class YouTubeUploadRequest(BaseModel):
    job_id: str
    title: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="", max_length=5000)
    tags: List[str] = Field(default_factory=list)
    privacy_status: Literal["private", "unlisted", "public"] = "private"
    is_short: bool = True
    simulate: bool = False


class YouTubeUploadResponse(BaseModel):
    status: Literal["uploaded", "simulated"]
    video_id: str
    watch_url: str
    title: str
    privacy_status: str
    message: str
