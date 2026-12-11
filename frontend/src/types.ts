export type MediaType = 'image' | 'video';
export type AspectRatio = '9:16' | '16:9' | '1:1';
export type StylePreset = 'cinematic' | 'warm_vlog' | 'energetic' | 'minimal' | 'cyber';
export type SubtitlePosition = 'bottom' | 'center' | 'top';
export type VoiceMode = 'subtitle_only' | 'edge_tts';
export type PrivacyStatus = 'private' | 'unlisted' | 'public';

export interface MediaItem {
  id: string;
  filename: string;
  media_type: MediaType;
  url: string;
  duration: number;
  width?: number | null;
  height?: number | null;
}

export interface SubtitleConfig {
  font_id: string;
  font_size: number;
  text_color: string;
  stroke_color: string;
  stroke_width: number;
  position: SubtitlePosition;
  show_topic_card: boolean;
}

export interface VoiceConfig {
  mode: VoiceMode;
  voice_name: string;
  rate: string;
}

export interface RenderRequest {
  media_items: MediaItem[];
  topic: string;
  content: string;
  subtitle: SubtitleConfig;
  voice: VoiceConfig;
  bgm_id: string | null;
  bgm_volume: number;
  style: StylePreset;
  aspect_ratio: AspectRatio;
}

export interface RenderJobState {
  job_id: string;
  status: 'queued' | 'processing' | 'completed' | 'failed';
  progress: number;
  stage: string;
  output_url?: string | null;
  output_filename?: string | null;
  duration?: number | null;
  error?: string | null;
}

export interface FontOption {
  id: string;
  label: string;
  family: string;
  css_family: string;
  sample: string;
}

export interface BgmOption {
  id: string;
  label: string;
  mood: string;
  url: string;
  is_custom: boolean;
}

export interface StyleOption {
  id: StylePreset;
  label: string;
  subtitle: string;
  badge: string;
  accent: string;
  transition: string;
}

export interface VoiceOption {
  id: string;
  label: string;
}

export interface YouTubeStatus {
  has_client_secret: boolean;
  authenticated: boolean;
  channel_title?: string | null;
  redirect_uri: string;
}

export interface YouTubeUploadResponse {
  status: 'uploaded' | 'simulated';
  video_id: string;
  watch_url: string;
  title: string;
  privacy_status: string;
  message: string;
}
