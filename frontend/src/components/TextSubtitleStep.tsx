import React from 'react';
import { Mic, Subtitles, Type } from 'lucide-react';
import type { FontOption, SubtitleConfig, SubtitlePosition, VoiceConfig, VoiceOption } from '../types';

interface Props {
  topic: string;
  content: string;
  subtitle: SubtitleConfig;
  voice: VoiceConfig;
  fonts: FontOption[];
  voices: VoiceOption[];
  previewImageUrl?: string;
  onTopicChange: (val: string) => void;
  onContentChange: (val: string) => void;
  onSubtitleChange: (val: SubtitleConfig) => void;
  onVoiceChange: (val: VoiceConfig) => void;
}

const TEXT_COLORS = ['#FFFFFF', '#FDE047', '#38BDF8', '#FB7185', '#4ADE80'];
const POSITIONS: { id: SubtitlePosition; label: string }[] = [
  { id: 'bottom', label: '下方' },
  { id: 'center', label: '置中' },
  { id: 'top', label: '上方' },
];

export const TextSubtitleStep: React.FC<Props> = ({
  topic,
  content,
  subtitle,
  voice,
  fonts,
  voices,
  previewImageUrl,
  onTopicChange,
  onContentChange,
  onSubtitleChange,
  onVoiceChange,
}) => {
  const activeFont = fonts.find((f) => f.id === subtitle.font_id) || fonts[0];
  const sampleLine =
    content
      .split(/[\n。！？!?]/)
      .map((s) => s.trim())
      .find(Boolean) || '在這裡預覽你的繁體中文字幕樣式';

  const posAlignClass =
    subtitle.position === 'top'
      ? 'justify-start pt-10'
      : subtitle.position === 'center'
        ? 'justify-center'
        : 'justify-end pb-7';

  return (
    <div className="space-y-4">
      {/* Live visual preview */}
      <div className="relative mx-auto w-full max-w-[240px] aspect-[9/14] rounded-2xl overflow-hidden border border-zinc-800 bg-gradient-to-br from-zinc-900 via-violet-950/50 to-zinc-950 shadow-xl">
        {previewImageUrl && (
          <img
            src={previewImageUrl}
            alt=""
            className="absolute inset-0 w-full h-full object-cover opacity-55"
          />
        )}
        <div className="absolute inset-0 bg-gradient-to-b from-black/40 via-transparent to-black/65" />

        {topic.trim() && subtitle.show_topic_card && (
          <div className="absolute top-3 inset-x-3 text-center">
            <span
              className="inline-block px-3 py-1 rounded-lg bg-black/70 text-white font-bold text-xs tracking-wide"
              style={{ fontFamily: activeFont?.css_family }}
            >
              {topic}
            </span>
          </div>
        )}

        <div className={`relative h-full flex flex-col items-center px-4 text-center ${posAlignClass}`}>
          <p
            className="font-bold leading-snug break-words max-w-full"
            style={{
              fontFamily: activeFont?.css_family,
              fontSize: `${Math.round(subtitle.font_size * 0.34)}px`,
              color: subtitle.text_color,
              textShadow: `0 2px 6px ${subtitle.stroke_color}, 0 0 2px ${subtitle.stroke_color}`,
            }}
          >
            {sampleLine}
          </p>
        </div>
        <span className="absolute bottom-1.5 right-2 text-[10px] text-white/60">字幕即時預覽</span>
      </div>

      {/* Topic & Content */}
      <div className="rounded-2xl bg-zinc-900 border border-zinc-800 p-3.5 space-y-3">
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label className="text-xs font-semibold text-zinc-300">影片主題（選填）</label>
            <label className="flex items-center gap-1.5 text-[11px] text-zinc-400">
              <input
                type="checkbox"
                checked={subtitle.show_topic_card}
                onChange={(e) =>
                  onSubtitleChange({ ...subtitle, show_topic_card: e.target.checked })
                }
                className="rounded accent-violet-500"
              />
              片頭顯示標題卡
            </label>
          </div>
          <input
            type="text"
            value={topic}
            onChange={(e) => onTopicChange(e.target.value)}
            placeholder="例如：週末台北咖啡廳探店 ☕"
            className="w-full h-11 rounded-xl bg-zinc-950 border border-zinc-800 px-3.5 text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-violet-500"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-zinc-300 mb-1.5">
            字幕內容 / 旁白腳本（選填，換行或標點自動分句）
          </label>
          <textarea
            rows={4}
            value={content}
            onChange={(e) => onContentChange(e.target.value)}
            placeholder="輸入想呈現在影片上的文案內容，例如：&#10;今天帶大家來這間藏在巷弄裡的手沖咖啡。&#10;陽光灑進來超舒服，招牌拿鐵必點！"
            className="w-full rounded-xl bg-zinc-950 border border-zinc-800 p-3 text-sm text-white placeholder:text-zinc-600 focus:outline-none focus:border-violet-500 resize-none"
          />
        </div>
      </div>

      {/* Voice mode toggle */}
      <div className="rounded-2xl bg-zinc-900 border border-zinc-800 p-3.5 space-y-3">
        <div className="text-xs font-semibold text-zinc-300 flex items-center gap-1.5">
          <Mic className="w-4 h-4 text-violet-400" />
          內容呈現模式
        </div>
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            onClick={() => onVoiceChange({ ...voice, mode: 'subtitle_only' })}
            className={`min-h-[48px] rounded-xl border px-3 py-2 text-left transition ${
              voice.mode === 'subtitle_only'
                ? 'border-violet-500 bg-violet-500/15 text-white'
                : 'border-zinc-800 bg-zinc-950 text-zinc-400'
            }`}
          >
            <div className="text-xs font-bold flex items-center gap-1.5">
              <Subtitles className="w-3.5 h-3.5" /> 純動態字幕
            </div>
            <div className="text-[10px] opacity-75 mt-0.5">保留原片音效與 BGM</div>
          </button>

          <button
            type="button"
            onClick={() => onVoiceChange({ ...voice, mode: 'edge_tts' })}
            className={`min-h-[48px] rounded-xl border px-3 py-2 text-left transition ${
              voice.mode === 'edge_tts'
                ? 'border-violet-500 bg-violet-500/15 text-white'
                : 'border-zinc-800 bg-zinc-950 text-zinc-400'
            }`}
          >
            <div className="text-xs font-bold flex items-center gap-1.5">
              <Mic className="w-3.5 h-3.5" /> 免費 AI 旁白
            </div>
            <div className="text-[10px] opacity-75 mt-0.5">Edge-TTS 語音 + 對齊字幕</div>
          </button>
        </div>

        {voice.mode === 'edge_tts' && (
          <div className="pt-1 space-y-2">
            <label className="block text-[11px] text-zinc-400">選擇旁白人聲</label>
            <select
              value={voice.voice_name}
              onChange={(e) => onVoiceChange({ ...voice, voice_name: e.target.value })}
              className="w-full h-11 rounded-xl bg-zinc-950 border border-zinc-800 px-3 text-sm text-white"
            >
              {voices.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.label}
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* Font & Subtitle Size */}
      <div className="rounded-2xl bg-zinc-900 border border-zinc-800 p-3.5 space-y-3.5">
        <div className="text-xs font-semibold text-zinc-300 flex items-center gap-1.5">
          <Type className="w-4 h-4 text-violet-400" />
          字體與字幕大小
        </div>

        <div className="grid grid-cols-2 gap-2">
          {fonts.map((font) => {
            const active = font.id === subtitle.font_id;
            return (
              <button
                key={font.id}
                type="button"
                onClick={() => onSubtitleChange({ ...subtitle, font_id: font.id })}
                className={`min-h-[54px] rounded-xl border p-2.5 text-left transition ${
                  active
                    ? 'border-violet-500 bg-violet-500/15 text-white'
                    : 'border-zinc-800 bg-zinc-950 text-zinc-400'
                }`}
              >
                <div className="text-xs font-bold truncate" style={{ fontFamily: font.css_family }}>
                  {font.label}
                </div>
                <div
                  className="text-[11px] opacity-75 mt-0.5 truncate"
                  style={{ fontFamily: font.css_family }}
                >
                  繁體字幕 ABC
                </div>
              </button>
            );
          })}
        </div>

        <div>
          <div className="flex items-center justify-between text-xs mb-1.5">
            <span className="text-zinc-400">字幕大小</span>
            <span className="font-bold text-violet-300">{subtitle.font_size} px</span>
          </div>
          <input
            type="range"
            min={28}
            max={88}
            step={2}
            value={subtitle.font_size}
            onChange={(e) =>
              onSubtitleChange({ ...subtitle, font_size: parseInt(e.target.value, 10) })
            }
            className="w-full h-2"
          />
        </div>

        <div className="flex items-center justify-between gap-3">
          <div>
            <div className="text-[11px] text-zinc-400 mb-1.5">字體顏色</div>
            <div className="flex items-center gap-2">
              {TEXT_COLORS.map((hex) => (
                <button
                  key={hex}
                  type="button"
                  onClick={() => onSubtitleChange({ ...subtitle, text_color: hex })}
                  className={`w-7 h-7 rounded-full border-2 transition ${
                    subtitle.text_color === hex ? 'border-violet-400 scale-110' : 'border-zinc-700'
                  }`}
                  style={{ backgroundColor: hex }}
                  aria-label={hex}
                />
              ))}
            </div>
          </div>

          <div>
            <div className="text-[11px] text-zinc-400 mb-1.5">字幕位置</div>
            <div className="flex rounded-xl bg-zinc-950 p-1 border border-zinc-800">
              {POSITIONS.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => onSubtitleChange({ ...subtitle, position: p.id })}
                  className={`px-2.5 py-1 rounded-lg text-xs font-medium transition ${
                    subtitle.position === p.id
                      ? 'bg-violet-600 text-white'
                      : 'text-zinc-400'
                  }`}
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
