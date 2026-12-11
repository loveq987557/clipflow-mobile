import React, { useRef, useState } from 'react';
import { ArrowDown, ArrowUp, Film, ImagePlus, Loader2, Trash2 } from 'lucide-react';
import { api } from '../api';
import type { MediaItem } from '../types';

interface Props {
  items: MediaItem[];
  onChange: (items: MediaItem[]) => void;
}

export const MediaStep: React.FC<Props> = ({ items, onChange }) => {
  const inputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFiles = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setUploading(true);
    setError(null);
    try {
      const uploaded = await api.uploadMedia(files);
      onChange([...items, ...uploaded]);
    } catch (err) {
      setError(err instanceof Error ? err.message : '上傳失敗');
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = '';
    }
  };

  const moveItem = (index: number, delta: number) => {
    const target = index + delta;
    if (target < 0 || target >= items.length) return;
    const next = [...items];
    [next[index], next[target]] = [next[target], next[index]];
    onChange(next);
  };

  const updateDuration = (id: string, duration: number) => {
    onChange(items.map((it) => (it.id === id ? { ...it, duration } : it)));
  };

  const removeItem = (id: string) => {
    onChange(items.filter((it) => it.id !== id));
  };

  const totalSec = items.reduce((acc, it) => acc + it.duration, 0);

  return (
    <div className="space-y-4">
      <input
        ref={inputRef}
        type="file"
        multiple
        accept="image/*,video/*"
        className="hidden"
        onChange={(e) => handleFiles(e.target.files)}
      />

      <button
        type="button"
        disabled={uploading}
        onClick={() => inputRef.current?.click()}
        className="w-full min-h-[132px] rounded-2xl border-2 border-dashed border-violet-500/40 bg-violet-500/5 active:scale-[0.99] transition flex flex-col items-center justify-center gap-2 p-5 text-center"
      >
        {uploading ? (
          <>
            <Loader2 className="w-8 h-8 text-violet-400 animate-spin" />
            <span className="text-sm font-semibold text-violet-300">正在上傳素材...</span>
          </>
        ) : (
          <>
            <div className="w-12 h-12 rounded-2xl bg-violet-500/20 flex items-center justify-center text-violet-300">
              <ImagePlus className="w-6 h-6" />
            </div>
            <div className="text-base font-bold text-white">點此上傳圖片或影片</div>
            <div className="text-xs text-zinc-400">
              支援多選相簿照片（JPG/PNG/WebP）與影片（MP4/MOV）
            </div>
          </>
        )}
      </button>

      {error && (
        <div className="rounded-xl bg-rose-500/15 border border-rose-500/30 px-3.5 py-2.5 text-xs text-rose-300">
          {error}
        </div>
      )}

      <div className="flex items-center justify-between text-xs text-zinc-400 px-1">
        <span>已選素材：{items.length} 個</span>
        <span>預估片長：約 {totalSec.toFixed(1)} 秒</span>
      </div>

      {items.length === 0 ? (
        <div className="rounded-2xl bg-zinc-900/70 border border-zinc-800 p-6 text-center text-sm text-zinc-500">
          尚未加入任何素材。請先上傳至少一張圖片或一段影片，系統會自動套用運鏡與轉場！
        </div>
      ) : (
        <div className="space-y-2.5">
          {items.map((item, idx) => (
            <div
              key={item.id}
              className="rounded-2xl bg-zinc-900 border border-zinc-800 p-2.5 flex items-center gap-3"
            >
              <div className="relative w-16 h-20 rounded-xl overflow-hidden bg-zinc-950 shrink-0 flex items-center justify-center">
                {item.media_type === 'image' ? (
                  <img src={item.url} alt="" className="w-full h-full object-cover" />
                ) : (
                  <video src={item.url} className="w-full h-full object-cover" muted playsInline />
                )}
                <span className="absolute bottom-1 left-1 text-[10px] font-bold px-1.5 py-0.5 rounded bg-black/70 text-white flex items-center gap-0.5">
                  {item.media_type === 'video' ? <Film className="w-2.5 h-2.5" /> : null}
                  {item.media_type === 'image' ? '圖片' : '影片'}
                </span>
              </div>

              <div className="flex-1 min-w-0 space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-zinc-200 truncate">
                    #{idx + 1} {item.filename}
                  </span>
                </div>

                {item.media_type === 'image' ? (
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] text-zinc-400 shrink-0">
                      停留 {item.duration.toFixed(1)}s
                    </span>
                    <input
                      type="range"
                      min={1.5}
                      max={8}
                      step={0.5}
                      value={item.duration}
                      onChange={(e) => updateDuration(item.id, parseFloat(e.target.value))}
                      className="w-full h-1.5"
                    />
                  </div>
                ) : (
                  <div className="text-[11px] text-zinc-400">
                    影片長度：{item.duration.toFixed(1)} 秒
                  </div>
                )}
              </div>

              <div className="flex flex-col gap-1 shrink-0">
                <button
                  type="button"
                  onClick={() => moveItem(idx, -1)}
                  disabled={idx === 0}
                  className="w-8 h-8 rounded-lg bg-zinc-800 flex items-center justify-center text-zinc-300 disabled:opacity-30 active:bg-zinc-700"
                  aria-label="上移"
                >
                  <ArrowUp className="w-4 h-4" />
                </button>
                <button
                  type="button"
                  onClick={() => moveItem(idx, 1)}
                  disabled={idx === items.length - 1}
                  className="w-8 h-8 rounded-lg bg-zinc-800 flex items-center justify-center text-zinc-300 disabled:opacity-30 active:bg-zinc-700"
                  aria-label="下移"
                >
                  <ArrowDown className="w-4 h-4" />
                </button>
              </div>

              <button
                type="button"
                onClick={() => removeItem(item.id)}
                className="w-9 h-9 rounded-xl bg-rose-500/10 text-rose-400 flex items-center justify-center active:bg-rose-500/20 shrink-0"
                aria-label="刪除"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
