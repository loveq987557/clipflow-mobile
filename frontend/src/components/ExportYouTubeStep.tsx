import React, { useEffect, useRef, useState } from 'react';
import {
  CheckCircle2,
  Download,
  ExternalLink,
  KeyRound,
  Loader2,
  Sparkles,
  UploadCloud,
  Youtube,
} from 'lucide-react';
import { api } from '../api';
import type {
  AspectRatio,
  PrivacyStatus,
  RenderJobState,
  YouTubeStatus,
  YouTubeUploadResponse,
} from '../types';

interface Props {
  job: RenderJobState | null;
  topic: string;
  content: string;
  aspectRatio: AspectRatio;
  canRender: boolean;
  onStartRender: () => void;
}

export const ExportYouTubeStep: React.FC<Props> = ({
  job,
  topic,
  content,
  aspectRatio,
  canRender,
  onStartRender,
}) => {
  const secretInputRef = useRef<HTMLInputElement>(null);
  const [ytStatus, setYtStatus] = useState<YouTubeStatus | null>(null);
  const [title, setTitle] = useState(topic || '我的自動剪輯短片');
  const [description, setDescription] = useState(content || '使用 ClipFlow Mobile 自動剪輯生成');
  const [tagsText, setTagsText] = useState('Shorts, Vlog, 自動剪輯');
  const [privacy, setPrivacy] = useState<PrivacyStatus>('private');
  const [isShort, setIsShort] = useState(aspectRatio === '9:16');
  const [uploadingYt, setUploadingYt] = useState(false);
  const [ytResult, setYtResult] = useState<YouTubeUploadResponse | null>(null);
  const [ytError, setYtError] = useState<string | null>(null);
  const [secretMsg, setSecretMsg] = useState<string | null>(null);

  useEffect(() => {
    if (topic) setTitle(topic);
  }, [topic]);

  useEffect(() => {
    if (content) setDescription(content);
  }, [content]);

  useEffect(() => {
    setIsShort(aspectRatio === '9:16');
  }, [aspectRatio]);

  const refreshYtStatus = async () => {
    try {
      const s = await api.getYouTubeStatus();
      setYtStatus(s);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    refreshYtStatus();
  }, []);

  const handleUploadSecret = async (file: File | undefined) => {
    if (!file) return;
    setYtError(null);
    setSecretMsg(null);
    try {
      const res = await api.uploadYouTubeSecret(file);
      setSecretMsg(res.message);
      await refreshYtStatus();
    } catch (err) {
      setYtError(err instanceof Error ? err.message : '憑證上傳失敗');
    }
  };

  const handleConnectYouTube = async () => {
    setYtError(null);
    try {
      const { auth_url } = await api.getYouTubeAuthUrl();
      window.location.href = auth_url;
    } catch (err) {
      setYtError(err instanceof Error ? err.message : '無法建立授權連結');
    }
  };

  const handleUploadToYouTube = async (simulate: boolean) => {
    if (!job?.job_id) return;
    setUploadingYt(true);
    setYtError(null);
    setYtResult(null);
    try {
      const tags = tagsText
        .split(/[,，\s]+/)
        .map((t) => t.trim())
        .filter(Boolean);
      const res = await api.uploadToYouTube({
        job_id: job.job_id,
        title: title.trim() || '未命名影片',
        description,
        tags,
        privacy_status: privacy,
        is_short: isShort,
        simulate,
      });
      setYtResult(res);
    } catch (err) {
      setYtError(err instanceof Error ? err.message : '上傳失敗');
    } finally {
      setUploadingYt(false);
    }
  };

  const isRendering = job?.status === 'queued' || job?.status === 'processing';
  const isCompleted = job?.status === 'completed' && Boolean(job.output_url);

  return (
    <div className="space-y-4">
      {/* Render trigger card */}
      <div className="rounded-2xl bg-zinc-900 border border-zinc-800 p-4 space-y-3">
        <div className="flex items-center justify-between">
          <div>
            <div className="text-sm font-bold text-white">自動剪輯輸出</div>
            <div className="text-xs text-zinc-400">FFmpeg 合成・H.264 720p HD・手機與 YouTube 最佳化</div>
          </div>
        </div>

        <button
          type="button"
          disabled={!canRender || isRendering}
          onClick={onStartRender}
          className="w-full min-h-[50px] rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-lg shadow-violet-900/30 disabled:opacity-40 active:scale-[0.99] transition"
        >
          {isRendering ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              自動剪輯中 ({job?.progress ?? 0}%)
            </>
          ) : (
            <>
              <Sparkles className="w-4 h-4" />
              {isCompleted ? '重新自動剪輯' : '一鍵開始自動剪輯'}
            </>
          )}
        </button>

        {isRendering && job && (
          <div className="space-y-1.5">
            <div className="w-full h-2 rounded-full bg-zinc-800 overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-violet-500 to-fuchsia-500 transition-all duration-300"
                style={{ width: `${job.progress}%` }}
              />
            </div>
            <div className="text-xs text-zinc-400 text-center">{job.stage}</div>
          </div>
        )}

        {job?.status === 'failed' && (
          <div className="rounded-xl bg-rose-500/15 border border-rose-500/30 p-3 text-xs text-rose-300">
            剪輯失敗：{job.error}
          </div>
        )}

        {isCompleted && job?.output_url && (
          <div className="space-y-3 pt-1">
            <video
              src={job.output_url}
              controls
              playsInline
              className="w-full max-h-[380px] rounded-xl bg-black border border-zinc-800"
            />
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span className="flex items-center gap-1 text-emerald-400 font-semibold">
                <CheckCircle2 className="w-4 h-4" /> 剪輯完成（{job.duration}s）
              </span>
              <a
                href={job.output_url}
                download={job.output_filename || 'clipflow.mp4'}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-zinc-800 text-white font-semibold active:bg-zinc-700"
              >
                <Download className="w-3.5 h-3.5" /> 下載 MP4
              </a>
            </div>
          </div>
        )}
      </div>

      {/* YouTube Data API v3 Upload Panel */}
      <div className="rounded-2xl bg-zinc-900 border border-zinc-800 p-4 space-y-3.5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-xl bg-red-600/20 text-red-400 flex items-center justify-center">
              <Youtube className="w-5 h-5" />
            </div>
            <div>
              <div className="text-sm font-bold text-white">上傳至 YouTube</div>
              <div className="text-[11px] text-zinc-400">官方 YouTube Data API v3</div>
            </div>
          </div>
          {ytStatus?.authenticated ? (
            <span className="text-[11px] px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-300 font-semibold">
              已綁定{ytStatus.channel_title ? `：${ytStatus.channel_title}` : ''}
            </span>
          ) : (
            <span className="text-[11px] px-2.5 py-1 rounded-full bg-zinc-800 text-zinc-400">
              尚未登入帳號
            </span>
          )}
        </div>

        {/* OAuth setup box when not connected */}
        {!ytStatus?.authenticated && (
          <div className="rounded-xl bg-zinc-950 border border-zinc-800 p-3 space-y-2.5 text-xs">
            <input
              ref={secretInputRef}
              type="file"
              accept=".json,application/json"
              className="hidden"
              onChange={(e) => handleUploadSecret(e.target.files?.[0])}
            />
            <div className="text-zinc-300 font-semibold flex items-center gap-1.5">
              <KeyRound className="w-3.5 h-3.5 text-amber-400" />
              綁定你的 YouTube 頻道（首次設定）
            </div>
            <p className="text-zinc-400 leading-relaxed">
              至 Google Cloud Console 啟用 <strong>YouTube Data API v3</strong>，建立 OAuth 2.0 憑證並加入重新導向 URI：
              <code className="block mt-1 px-2 py-1 rounded bg-zinc-900 text-violet-300 text-[10px] break-all">
                {ytStatus?.redirect_uri || 'http://localhost:8000/api/youtube/callback'}
              </code>
            </p>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => secretInputRef.current?.click()}
                className="flex-1 min-h-[40px] rounded-lg bg-zinc-800 text-zinc-200 font-semibold px-2.5"
              >
                {ytStatus?.has_client_secret ? '✅ 已載入憑證（可更換）' : '1. 上傳 client_secret.json'}
              </button>
              <button
                type="button"
                disabled={!ytStatus?.has_client_secret}
                onClick={handleConnectYouTube}
                className="flex-1 min-h-[40px] rounded-lg bg-red-600 text-white font-semibold px-2.5 disabled:opacity-35"
              >
                2. Google 授權登入
              </button>
            </div>
            {secretMsg && <div className="text-emerald-400">{secretMsg}</div>}
          </div>
        )}

        {/* Metadata form */}
        <div className="space-y-2.5">
          <div>
            <label className="block text-xs text-zinc-400 mb-1">YouTube 影片標題</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={100}
              className="w-full h-11 rounded-xl bg-zinc-950 border border-zinc-800 px-3 text-sm text-white"
            />
          </div>

          <div>
            <label className="block text-xs text-zinc-400 mb-1">影片簡介</label>
            <textarea
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full rounded-xl bg-zinc-950 border border-zinc-800 p-3 text-sm text-white resize-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="block text-xs text-zinc-400 mb-1">隱私設定</label>
              <select
                value={privacy}
                onChange={(e) => setPrivacy(e.target.value as PrivacyStatus)}
                className="w-full h-11 rounded-xl bg-zinc-950 border border-zinc-800 px-3 text-sm text-white"
              >
                <option value="private">私人（先確認）</option>
                <option value="unlisted">不公開</option>
                <option value="public">公開發布</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-zinc-400 mb-1">標籤（逗號分隔）</label>
              <input
                type="text"
                value={tagsText}
                onChange={(e) => setTagsText(e.target.value)}
                className="w-full h-11 rounded-xl bg-zinc-950 border border-zinc-800 px-3 text-sm text-white"
              />
            </div>
          </div>

          <label className="flex items-center gap-2 text-xs text-zinc-300 pt-1">
            <input
              type="checkbox"
              checked={isShort}
              onChange={(e) => setIsShort(e.target.checked)}
              className="rounded accent-red-500"
            />
            以 YouTube Shorts 發布（自動附加 #Shorts 標籤）
          </label>
        </div>

        <div className="flex gap-2">
          <button
            type="button"
            disabled={!isCompleted || !ytStatus?.authenticated || uploadingYt}
            onClick={() => handleUploadToYouTube(false)}
            className="flex-1 min-h-[48px] rounded-xl bg-red-600 text-white font-bold text-sm flex items-center justify-center gap-2 disabled:opacity-35 active:scale-[0.99]"
          >
            {uploadingYt ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <UploadCloud className="w-4 h-4" />
            )}
            正式上傳至 YouTube
          </button>

          {!ytStatus?.authenticated && (
            <button
              type="button"
              disabled={!isCompleted || uploadingYt}
              onClick={() => handleUploadToYouTube(true)}
              className="min-h-[48px] px-3.5 rounded-xl bg-zinc-800 text-zinc-200 font-semibold text-xs disabled:opacity-35"
            >
              模擬上傳測試
            </button>
          )}
        </div>

        {ytError && (
          <div className="rounded-xl bg-rose-500/15 border border-rose-500/30 p-3 text-xs text-rose-300">
            {ytError}
          </div>
        )}

        {ytResult && (
          <div className="rounded-xl bg-emerald-500/15 border border-emerald-500/30 p-3 space-y-1.5 text-xs text-emerald-200">
            <div className="font-bold flex items-center gap-1.5">
              <CheckCircle2 className="w-4 h-4" /> {ytResult.message}
            </div>
            <a
              href={ytResult.watch_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-emerald-300 underline break-all"
            >
              {ytResult.watch_url} <ExternalLink className="w-3 h-3" />
            </a>
          </div>
        )}
      </div>
    </div>
  );
};
