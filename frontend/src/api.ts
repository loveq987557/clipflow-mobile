import type {
  BgmOption,
  FontOption,
  MediaItem,
  PrivacyStatus,
  RenderJobState,
  RenderRequest,
  StyleOption,
  VoiceOption,
  YouTubeStatus,
  YouTubeUploadResponse,
} from './types';

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      msg = data.detail || data.message || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getFonts: () => requestJson<FontOption[]>('/api/assets/fonts'),
  getStyles: () => requestJson<StyleOption[]>('/api/assets/styles'),
  getVoices: () => requestJson<VoiceOption[]>('/api/assets/voices'),
  getBgmList: () => requestJson<BgmOption[]>('/api/assets/bgm'),

  uploadMedia: async (files: FileList | File[]): Promise<MediaItem[]> => {
    const form = new FormData();
    Array.from(files).forEach((f) => form.append('files', f));
    return requestJson<MediaItem[]>('/api/media/upload', { method: 'POST', body: form });
  },

  uploadBgm: async (file: File): Promise<BgmOption> => {
    const form = new FormData();
    form.append('file', file);
    return requestJson<BgmOption>('/api/assets/bgm/upload', { method: 'POST', body: form });
  },

  startRender: (payload: RenderRequest) =>
    requestJson<RenderJobState>('/api/jobs/render', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  getJob: (jobId: string) => requestJson<RenderJobState>(`/api/jobs/${jobId}`),

  getYouTubeStatus: () => requestJson<YouTubeStatus>('/api/youtube/status'),

  uploadYouTubeSecret: async (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return requestJson<{ ok: boolean; message: string }>('/api/youtube/client-secret', {
      method: 'POST',
      body: form,
    });
  },

  getYouTubeAuthUrl: () => requestJson<{ auth_url: string; state: string }>('/api/youtube/auth-url'),

  disconnectYouTube: () =>
    requestJson<{ ok: boolean }>('/api/youtube/disconnect', { method: 'POST' }),

  uploadToYouTube: (payload: {
    job_id: string;
    title: string;
    description: string;
    tags: string[];
    privacy_status: PrivacyStatus;
    is_short: boolean;
    simulate: boolean;
  }) =>
    requestJson<YouTubeUploadResponse>('/api/youtube/upload', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
};
