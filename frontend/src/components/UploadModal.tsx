import React, { useState, useRef } from 'react';
import {
  X,
  UploadCloud,
  FileText,
  Headphones,
  Video,
  Link2,
  Cpu,
  ArrowRight,
  Trash2,
  AlertCircle,
} from 'lucide-react';
import { api } from '../services/api';
import { Lecture } from '../types';

interface UploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onUploadComplete: (newLecture: Lecture) => void;
}

export const UploadModal: React.FC<UploadModalProps> = ({
  isOpen,
  onClose,
  onUploadComplete,
}) => {
  const [file, setFile] = useState<File | null>(null);
  const [lectureUrl, setLectureUrl] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [progressPercent, setProgressPercent] = useState(0);
  const [progressMessage, setProgressMessage] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  if (!isOpen) return null;

  const resetState = () => {
    setFile(null);
    setLectureUrl('');
    setProgressPercent(0);
    setProgressMessage('');
    setError(null);
    setIsUploading(false);
  };

  const handleClose = () => {
    if (isUploading) return;
    resetState();
    onClose();
  };

  const handleFileDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    setError(null);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setFile(e.dataTransfer.files[0]);
      setLectureUrl('');
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setError(null);
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setLectureUrl('');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file && !lectureUrl.trim()) return;

    setError(null);
    setIsUploading(true);
    setProgressPercent(5);
    setProgressMessage('Starting ingestion job...');

    try {
      const newLec = file
        ? await api.uploadFile(file, (msg, pct) => {
            setProgressMessage(msg);
            setProgressPercent(pct);
          })
        : await api.uploadLink(lectureUrl.trim(), (msg, pct) => {
            setProgressMessage(msg);
            setProgressPercent(pct);
          });

      setProgressPercent(100);
      setProgressMessage('Lecture ready!');
      setTimeout(() => {
        resetState();
        onUploadComplete(newLec);
        onClose();
      }, 450);
    } catch (err) {
      setIsUploading(false);
      setProgressPercent(0);
      setError(err instanceof Error ? err.message : 'Upload failed. Please check your file or URL.');
    }
  };

  const isPdf = file?.name.toLowerCase().endsWith('.pdf');
  const isAudio =
    file?.type.includes('audio') ||
    ['.mp3', '.wav', '.m4a', '.ogg', '.flac'].some((ext) => file?.name.toLowerCase().endsWith(ext));
  const canSubmit = !!file || lectureUrl.trim().length > 0;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm"
      onClick={handleClose}
    >
      <div
        className="bg-slate-900 border border-slate-800 rounded-3xl w-full max-w-lg shadow-2xl overflow-hidden relative"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="absolute -top-16 -right-16 w-44 h-44 bg-indigo-600/20 rounded-full blur-3xl pointer-events-none" />

        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-violet-500 text-white flex items-center justify-center shadow-md shadow-indigo-600/25">
              <UploadCloud className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-white">Upload Lecture</h3>
              <p className="text-xs text-slate-400">Drop a file or paste a lecture link</p>
            </div>
          </div>
          {!isUploading && (
            <button
              onClick={handleClose}
              className="text-slate-400 hover:text-slate-200 p-1.5 rounded-xl hover:bg-slate-800 transition-colors"
              aria-label="Close upload modal"
            >
              <X className="w-5 h-5" />
            </button>
          )}
        </div>

        {/* Body */}
        <div className="p-6">
          {isUploading ? (
            <div className="py-6 space-y-6">
              <div className="text-center space-y-2">
                <div className="inline-flex p-3 rounded-2xl bg-indigo-500/10 text-indigo-400 mb-2 border border-indigo-500/20 animate-pulse">
                  <Cpu className="w-8 h-8 animate-spin" style={{ animationDuration: '5s' }} />
                </div>
                <h4 className="text-base font-semibold text-white">Processing Lecture</h4>
                <p className="text-xs text-slate-400 max-w-sm mx-auto">{progressMessage}</p>
              </div>

              <div className="space-y-1.5">
                <div className="flex justify-between text-xs font-mono text-slate-400">
                  <span>Background Job Progress</span>
                  <span className="text-indigo-400 font-bold">{progressPercent}%</span>
                </div>
                <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden border border-slate-700/50">
                  <div
                    className="bg-gradient-to-r from-indigo-500 via-violet-500 to-emerald-400 h-full rounded-full transition-all duration-300"
                    style={{ width: `${progressPercent}%` }}
                  />
                </div>
              </div>

              <div className="grid grid-cols-4 gap-2 pt-2 text-[11px] text-center font-mono">
                {[
                  { label: '1. Upload', min: 10 },
                  { label: '2. Parse', min: 25 },
                  { label: '3. Index', min: 55 },
                  { label: '4. Ready', min: 95 },
                ].map((step) => (
                  <div
                    key={step.label}
                    className={`p-2 rounded-xl border ${
                      progressPercent >= step.min
                        ? step.min === 95
                          ? 'border-emerald-500/50 bg-emerald-500/10 text-emerald-300 font-bold'
                          : 'border-indigo-500/50 bg-indigo-500/10 text-indigo-300 font-bold'
                        : 'border-slate-800 text-slate-500'
                    }`}
                  >
                    {step.label}
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-5">
              {error && (
                <div className="flex items-start gap-2.5 p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
                  <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                  <span>{error}</span>
                </div>
              )}

              {/* Option 1: Drop File */}
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">
                  Drop File
                </label>
                <div
                  onDragOver={(e) => {
                    e.preventDefault();
                    setIsDragging(true);
                  }}
                  onDragLeave={() => setIsDragging(false)}
                  onDrop={handleFileDrop}
                  onClick={() => fileInputRef.current?.click()}
                  className={`border-2 border-dashed rounded-2xl p-6 text-center cursor-pointer transition-all ${
                    file
                      ? 'border-indigo-500/80 bg-indigo-500/10'
                      : isDragging
                      ? 'border-indigo-400 bg-indigo-500/10'
                      : 'border-slate-700/80 hover:border-indigo-500/50 bg-slate-800/40 hover:bg-slate-800/70'
                  }`}
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".pdf,.mp4,.webm,.mov,.mp3,.wav,.m4a,.ogg,.flac,.txt,.md,.srt,.vtt"
                    className="hidden"
                    onChange={handleFileChange}
                  />

                  {file ? (
                    <div className="flex items-center justify-between gap-3 text-left">
                      <div className="flex items-center gap-3 min-w-0">
                        <div className="p-3 rounded-xl bg-indigo-500/20 text-indigo-400 flex-shrink-0">
                          {isPdf ? (
                            <FileText className="w-6 h-6" />
                          ) : isAudio ? (
                            <Headphones className="w-6 h-6" />
                          ) : (
                            <Video className="w-6 h-6" />
                          )}
                        </div>
                        <div className="min-w-0">
                          <p className="text-sm font-bold text-white truncate">{file.name}</p>
                          <p className="text-xs text-slate-400">
                            {(file.size / (1024 * 1024)).toFixed(2)} MB • Ready to process
                          </p>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          setFile(null);
                        }}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-slate-800 transition-colors"
                        title="Remove file"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      <div className="w-12 h-12 mx-auto rounded-2xl bg-slate-800 flex items-center justify-center border border-slate-700/80">
                        <UploadCloud className="w-6 h-6 text-indigo-400" />
                      </div>
                      <div>
                        <p className="text-sm font-semibold text-slate-200">
                          Drop video, audio, PDF or transcript here, or{' '}
                          <span className="text-indigo-400 underline">browse</span>
                        </p>
                        <p className="text-xs text-slate-500 mt-1">
                          PDF, MP4, WebM, MP3, WAV, SRT, VTT, TXT, MD (max 100MB)
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Divider */}
              <div className="relative flex items-center justify-center">
                <div className="border-t border-slate-800 w-full" />
                <span className="bg-slate-900 px-3 text-[11px] font-mono font-bold uppercase tracking-wider text-slate-500 flex-shrink-0">
                  Or
                </span>
                <div className="border-t border-slate-800 w-full" />
              </div>

              {/* Option 2: Paste Link */}
              <div>
                <label className="block text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">
                  Upload Link
                </label>
                <div className="relative">
                  <input
                    type="url"
                    placeholder="Paste YouTube or video URL (https://...)"
                    value={lectureUrl}
                    onChange={(e) => {
                      setError(null);
                      setLectureUrl(e.target.value);
                      if (e.target.value.trim()) setFile(null);
                    }}
                    className="w-full bg-slate-800/90 border border-slate-700/80 rounded-xl pl-10 pr-10 py-3 text-xs sm:text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/40 focus:border-indigo-500 transition-all shadow-inner"
                  />
                  <Link2 className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                  {lectureUrl && (
                    <button
                      type="button"
                      onClick={() => setLectureUrl('')}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-200"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </div>

              {/* Actions */}
              <div className="pt-2 flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={handleClose}
                  className="px-4 py-2.5 text-xs font-semibold text-slate-400 hover:text-slate-200 transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={!canSubmit}
                  className="flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-indigo-500 hover:from-indigo-500 hover:to-indigo-400 disabled:opacity-40 disabled:pointer-events-none text-white text-xs sm:text-sm font-semibold shadow-md shadow-indigo-600/30 transition-all active:scale-95"
                >
                  <span>Process Lecture</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
};
