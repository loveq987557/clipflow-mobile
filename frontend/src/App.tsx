import { useEffect, useState } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Clapperboard,
  ImagePlus,
  Music2,
  Type,
  Youtube,
} from 'lucide-react';
import { api } from './api';
import { MediaStep } from './components/MediaStep';
import { TextSubtitleStep } from './components/TextSubtitleStep';
import { StyleMusicStep } from './components/StyleMusicStep';
import { ExportYouTubeStep } from './components/ExportYouTubeStep';
import type {
  AspectRatio,
  BgmOption,
  FontOption,
  MediaItem,
  RenderJobState,
  StyleOption,
  StylePreset,
  SubtitleConfig,
  VoiceConfig,
  VoiceOption,
} from './types';

const STEPS = [
  { id: 0, label: '素材', icon: ImagePlus },
  { id: 1, label: '文案字幕', icon: Type },
  { id: 2, label: '風格音樂', icon: Music2 },
  { id: 3, label: '輸出 YT', icon: Youtube },
];

export default function App() {
  const [step, setStep] = useState(0);

  // Catalogs from backend
  const [fonts, setFonts] = useState<FontOption[]>([]);
  const [styles, setStyles] = useState<StyleOption[]>([]);
  const [voices, setVoices] = useState<VoiceOption[]>([]);
  const [bgmList, setBgmList] = useState<BgmOption[]>([]);

  // User project state
  const [mediaItems, setMediaItems] = useState<MediaItem[]>([]);
  const [topic, setTopic] = useState('');
  const [content, setContent] = useState('');
  const [subtitle, setSubtitle] = useState<SubtitleConfig>({
    font_id: 'noto_sans_tc',
    font_size: 54,
    text_color: '#FFFFFF',
    stroke_color: '#000000',
    stroke_width: 3,
    position: 'bottom',
    show_topic_card: true,
  });
  const [voice, setVoice] = useState<VoiceConfig>({
    mode: 'subtitle_only',
    voice_name: 'zh-TW-HsiaoChenNeural',
    rate: '+0%',
  });
  const [style, setStyle] = useState<StylePreset>('cinematic');
  const [aspectRatio, setAspectRatio] = useState<AspectRatio>('9:16');
  const [bgmId, setBgmId] = useState<string | null>('warm_lofi');
  const [bgmVolume, setBgmVolume] = useState(0.28);

  // Render job state
  const [job, setJob] = useState<RenderJobState | null>(null);

  useEffect(() => {
    Promise.all([api.getFonts(), api.getStyles(), api.getVoices(), api.getBgmList()])
      .then(([f, s, v, b]) => {
        setFonts(f);
        setStyles(s);
        setVoices(v);
        setBgmList(b);
      })
      .catch(() => {});
  }, []);

  // Poll render status while processing
  useEffect(() => {
    if (!job || (job.status !== 'queued' && job.status !== 'processing')) return;
    let failCount = 0;
    const timer = window.setInterval(async () => {
      try {
        const next = await api.getJob(job.job_id);
        failCount = 0;
        setJob(next);
      } catch (err) {
        failCount += 1;
        const msg = err instanceof Error ? err.message : '';
        if (msg.includes('找不到剪輯任務') || failCount >= 6) {
          setJob((prev) =>
            prev
              ? {
                  ...prev,
                  status: 'failed',
                  stage: '剪輯中斷',
                  error:
                    '伺服器重啟或記憶體不足導致任務中斷（免費方案建議上傳 30 秒內影片），請重新點擊剪輯再試一次。',
                }
              : prev
          );
        }
      }
    }, 1000);
    return () => window.clearInterval(timer);
  }, [job]);

  const handleStartRender = async () => {
    if (mediaItems.length === 0) return;
    const created = await api.startRender({
      media_items: mediaItems,
      topic,
      content,
      subtitle,
      voice,
      bgm_id: bgmId,
      bgm_volume: bgmVolume,
      style,
      aspect_ratio: aspectRatio,
    });
    setJob(created);
  };

  const firstImage = mediaItems.find((m) => m.media_type === 'image')?.url;

  return (
    <div className="min-h-[100dvh] bg-zinc-950 text-zinc-100 flex justify-center">
      <div className="w-full max-w-[440px] min-h-[100dvh] flex flex-col bg-zinc-950 sm:border-x sm:border-zinc-900">
        {/* Top App Bar */}
        <header className="sticky top-0 z-20 bg-zinc-950/90 backdrop-blur-md border-b border-zinc-900 px-4 pb-3 safe-pt">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-violet-500 to-fuchsia-500 flex items-center justify-center shadow-md shadow-violet-900/40">
                <Clapperboard className="w-4 h-4 text-white" />
              </div>
              <div>
                <h1 className="text-sm font-black tracking-tight text-white">ClipFlow Mobile</h1>
                <p className="text-[10px] text-zinc-400">手機自動剪輯・一鍵上傳 YouTube</p>
              </div>
            </div>
            <span className="text-[10px] px-2 py-1 rounded-full bg-zinc-900 border border-zinc-800 text-zinc-400 font-medium">
              {aspectRatio}
            </span>
          </div>

          {/* 4-Step Tabs */}
          <nav className="grid grid-cols-4 gap-1.5">
            {STEPS.map((s) => {
              const Icon = s.icon;
              const active = step === s.id;
              return (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => setStep(s.id)}
                  className={`min-h-[40px] rounded-xl flex items-center justify-center gap-1 text-[11px] font-bold transition ${
                    active
                      ? 'bg-violet-600 text-white shadow-sm shadow-violet-900/50'
                      : 'bg-zinc-900 text-zinc-400 active:bg-zinc-800'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  <span>{s.label}</span>
                </button>
              );
            })}
          </nav>
        </header>

        {/* Scrollable Content */}
        <main className="flex-1 px-4 py-4 pb-24">
          {step === 0 && <MediaStep items={mediaItems} onChange={setMediaItems} />}
          {step === 1 && (
            <TextSubtitleStep
              topic={topic}
              content={content}
              subtitle={subtitle}
              voice={voice}
              fonts={fonts}
              voices={voices}
              previewImageUrl={firstImage}
              onTopicChange={setTopic}
              onContentChange={setContent}
              onSubtitleChange={setSubtitle}
              onVoiceChange={setVoice}
            />
          )}
          {step === 2 && (
            <StyleMusicStep
              style={style}
              aspectRatio={aspectRatio}
              bgmId={bgmId}
              bgmVolume={bgmVolume}
              styles={styles}
              bgmList={bgmList}
              onStyleChange={setStyle}
              onAspectChange={setAspectRatio}
              onBgmChange={setBgmId}
              onBgmVolumeChange={setBgmVolume}
              onBgmUploaded={(item) => setBgmList((prev) => [...prev, item])}
            />
          )}
          {step === 3 && (
            <ExportYouTubeStep
              job={job}
              topic={topic}
              content={content}
              aspectRatio={aspectRatio}
              canRender={mediaItems.length > 0}
              onStartRender={handleStartRender}
            />
          )}
        </main>

        {/* Sticky Bottom Navigation Bar */}
        <footer className="fixed bottom-0 inset-x-0 z-20 flex justify-center pointer-events-none">
          <div className="w-full max-w-[440px] pointer-events-auto bg-zinc-950/95 backdrop-blur-md border-t border-zinc-900 px-4 pt-3 safe-pb flex items-center gap-2.5">
            <button
              type="button"
              disabled={step === 0}
              onClick={() => setStep((s) => Math.max(0, s - 1))}
              className="h-12 px-4 rounded-xl bg-zinc-900 border border-zinc-800 text-zinc-200 font-semibold text-sm flex items-center gap-1 disabled:opacity-30 active:bg-zinc-800"
            >
              <ChevronLeft className="w-4 h-4" /> 上一步
            </button>
            {step < 3 ? (
              <button
                type="button"
                onClick={() => setStep((s) => Math.min(3, s + 1))}
                className="flex-1 h-12 rounded-xl bg-violet-600 text-white font-bold text-sm flex items-center justify-center gap-1 shadow-lg shadow-violet-900/40 active:scale-[0.99] transition"
              >
                下一步：{STEPS[step + 1].label}
                <ChevronRight className="w-4 h-4" />
              </button>
            ) : (
              <button
                type="button"
                disabled={mediaItems.length === 0 || job?.status === 'processing'}
                onClick={handleStartRender}
                className="flex-1 h-12 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 text-white font-bold text-sm disabled:opacity-40 active:scale-[0.99] transition"
              >
                {job?.status === 'completed' ? '再次剪輯' : '開始自動剪輯'}
              </button>
            )}
          </div>
        </footer>
      </div>
    </div>
  );
}
