import React, { useRef, useState } from 'react';
import { Music2, Pause, Play, Sparkles, Upload, Volume2 } from 'lucide-react';
import { api } from '../api';
import type { AspectRatio, BgmOption, StyleOption, StylePreset } from '../types';

interface Props {
  style: StylePreset;
  aspectRatio: AspectRatio;
  bgmId: string | null;
  bgmVolume: number;
  styles: StyleOption[];
  bgmList: BgmOption[];
  onStyleChange: (s: StylePreset) => void;
  onAspectChange: (a: AspectRatio) => void;
  onBgmChange: (id: string | null) => void;
  onBgmVolumeChange: (v: number) => void;
  onBgmUploaded: (item: BgmOption) => void;
}

const ASPECTS: { id: AspectRatio; label: string; desc: string }[] = [
  { id: '9:16', label: '9:16 直式', desc: 'YT Shorts' },
  { id: '16:9', label: '16:9 橫式', desc: '一般 YT' },
  { id: '1:1', label: '1:1 方形', desc: '社群貼文' },
];

export const StyleMusicStep: React.FC<Props> = ({
  style,
  aspectRatio,
  bgmId,
  bgmVolume,
  styles,
  bgmList,
  onStyleChange,
  onAspectChange,
  onBgmChange,
  onBgmVolumeChange,
  onBgmUploaded,
}) => {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const bgmInputRef = useRef<HTMLInputElement>(null);
  const [playingId, setPlayingId] = useState<string | null>(null);
  const [uploadingBgm, setUploadingBgm] = useState(false);

  const togglePreview = (bgm: BgmOption) => {
    if (!audioRef.current) return;
    if (playingId === bgm.id) {
      audioRef.current.pause();
      setPlayingId(null);
      return;
    }
    audioRef.current.src = bgm.url;
    audioRef.current.volume = Math.max(0.2, bgmVolume);
    audioRef.current.play().catch(() => {});
    setPlayingId(bgm.id);
  };

  const handleUploadBgm = async (file: File | undefined) => {
    if (!file) return;
    setUploadingBgm(true);
    try {
      const added = await api.uploadBgm(file);
      onBgmUploaded(added);
      onBgmChange(added.id);
    } finally {
      setUploadingBgm(false);
      if (bgmInputRef.current) bgmInputRef.current.value = '';
    }
  };

  return (
    <div className="space-y-4">
      <audio ref={audioRef} onEnded={() => setPlayingId(null)} className="hidden" />
      <input
        ref={bgmInputRef}
        type="file"
        accept="audio/*"
        className="hidden"
        onChange={(e) => handleUploadBgm(e.target.files?.[0])}
      />

      {/* Aspect Ratio */}
      <div className="rounded-2xl bg-zinc-900 border border-zinc-800 p-3.5 space-y-2.5">
        <div className="text-xs font-semibold text-zinc-300">影片比例</div>
        <div className="grid grid-cols-3 gap-2">
          {ASPECTS.map((a) => (
            <button
              key={a.id}
              type="button"
              onClick={() => onAspectChange(a.id)}
              className={`min-h-[52px] rounded-xl border p-2 text-center transition ${
                aspectRatio === a.id
                  ? 'border-violet-500 bg-violet-500/15 text-white'
                  : 'border-zinc-800 bg-zinc-950 text-zinc-400'
              }`}
            >
              <div className="text-xs font-bold">{a.label}</div>
              <div className="text-[10px] opacity-75">{a.desc}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Video Style Presets */}
      <div className="rounded-2xl bg-zinc-900 border border-zinc-800 p-3.5 space-y-2.5">
        <div className="text-xs font-semibold text-zinc-300 flex items-center gap-1.5">
          <Sparkles className="w-4 h-4 text-violet-400" />
          影片風格（調色濾鏡 + 自動轉場）
        </div>
        <div className="space-y-2">
          {styles.map((st) => {
            const active = st.id === style;
            return (
              <button
                key={st.id}
                type="button"
                onClick={() => onStyleChange(st.id)}
                className={`w-full min-h-[58px] rounded-xl border p-3 flex items-center justify-between text-left transition ${
                  active
                    ? 'border-violet-500 bg-violet-500/15'
                    : 'border-zinc-800 bg-zinc-950'
                }`}
              >
                <div className="flex items-center gap-3 min-w-0">
                  <span
                    className="w-3 h-9 rounded-full shrink-0"
                    style={{ backgroundColor: st.accent }}
                  />
                  <div className="min-w-0">
                    <div className="text-sm font-bold text-white flex items-center gap-2">
                      {st.label}
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-300 font-mono">
                        {st.badge}
                      </span>
                    </div>
                    <div className="text-xs text-zinc-400 truncate">{st.subtitle}</div>
                  </div>
                </div>
                <div
                  className={`w-5 h-5 rounded-full border-2 shrink-0 ${
                    active ? 'border-violet-400 bg-violet-500' : 'border-zinc-700'
                  }`}
                />
              </button>
            );
          })}
        </div>
      </div>

      {/* Background Music */}
      <div className="rounded-2xl bg-zinc-900 border border-zinc-800 p-3.5 space-y-3">
        <div className="flex items-center justify-between">
          <div className="text-xs font-semibold text-zinc-300 flex items-center gap-1.5">
            <Music2 className="w-4 h-4 text-violet-400" />
            背景音樂
          </div>
          <button
            type="button"
            disabled={uploadingBgm}
            onClick={() => bgmInputRef.current?.click()}
            className="text-xs text-violet-300 flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-violet-500/15 active:bg-violet-500/25"
          >
            <Upload className="w-3.5 h-3.5" />
            {uploadingBgm ? '上傳中...' : '上傳音樂'}
          </button>
        </div>

        <div className="space-y-2">
          <button
            type="button"
            onClick={() => {
              audioRef.current?.pause();
              setPlayingId(null);
              onBgmChange(null);
            }}
            className={`w-full min-h-[46px] rounded-xl border px-3 py-2 flex items-center justify-between text-left ${
              bgmId === null
                ? 'border-violet-500 bg-violet-500/15 text-white'
                : 'border-zinc-800 bg-zinc-950 text-zinc-400'
            }`}
          >
            <span className="text-xs font-semibold">不使用背景音樂</span>
            <span className="text-[10px] opacity-70">靜音 / 原音</span>
          </button>

          {bgmList.map((bgm) => {
            const active = bgmId === bgm.id;
            const isPlaying = playingId === bgm.id;
            return (
              <div
                key={bgm.id}
                onClick={() => onBgmChange(bgm.id)}
                className={`min-h-[54px] rounded-xl border px-3 py-2 flex items-center justify-between gap-2 cursor-pointer transition ${
                  active
                    ? 'border-violet-500 bg-violet-500/15 text-white'
                    : 'border-zinc-800 bg-zinc-950 text-zinc-300'
                }`}
              >
                <div className="min-w-0">
                  <div className="text-xs font-bold truncate">{bgm.label}</div>
                  <div className="text-[11px] text-zinc-400 truncate">{bgm.mood}</div>
                </div>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    togglePreview(bgm);
                  }}
                  className="w-9 h-9 rounded-full bg-zinc-800 text-white flex items-center justify-center shrink-0 active:scale-95"
                  aria-label="試聽"
                >
                  {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4 ml-0.5" />}
                </button>
              </div>
            );
          })}
        </div>

        {bgmId && (
          <div className="pt-1">
            <div className="flex items-center justify-between text-xs mb-1">
              <span className="text-zinc-400 flex items-center gap-1">
                <Volume2 className="w-3.5 h-3.5" /> 背景音樂音量
              </span>
              <span className="text-violet-300 font-bold">{Math.round(bgmVolume * 100)}%</span>
            </div>
            <input
              type="range"
              min={0.05}
              max={0.8}
              step={0.05}
              value={bgmVolume}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                onBgmVolumeChange(v);
                if (audioRef.current) audioRef.current.volume = v;
              }}
              className="w-full h-2"
            />
          </div>
        )}
      </div>
    </div>
  );
};
