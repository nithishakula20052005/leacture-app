import React from 'react';
import { GraduationCap, Upload, Sparkles, Layers, Trash2 } from 'lucide-react';
import { Lecture } from '../types';

interface NavbarProps {
  lectures: Lecture[];
  activeLecture: Lecture | null;
  backendHealthy: boolean;
  aiMode?: string;
  onSelectLecture: (lecture: Lecture) => void;
  onDeleteLecture: (lecture: Lecture) => void;
  onOpenUpload: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({
  lectures,
  activeLecture,
  backendHealthy,
  aiMode,
  onSelectLecture,
  onDeleteLecture,
  onOpenUpload,
}) => {
  return (
    <header className="sticky top-0 z-40 bg-slate-900/90 backdrop-blur-md border-b border-slate-800">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-3">
        {/* Brand */}
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 via-indigo-500 to-violet-500 flex items-center justify-center shadow-lg shadow-indigo-500/20 ring-1 ring-white/10 flex-shrink-0">
            <GraduationCap className="w-6 h-6 text-white" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-bold text-lg tracking-tight bg-gradient-to-r from-white via-indigo-100 to-indigo-300 bg-clip-text text-transparent">
                LearnEasy
              </span>
              <span
                title={backendHealthy ? `Backend online • AI mode: ${aiMode || 'local'}` : 'Connecting to backend'}
                className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold border ${
                  backendHealthy
                    ? 'bg-emerald-500/10 text-emerald-300 border-emerald-500/25'
                    : 'bg-amber-500/10 text-amber-300 border-amber-500/25'
                }`}
              >
                <Sparkles className="w-3 h-3 mr-1" />
                {backendHealthy ? (aiMode && aiMode !== 'local-extractive' ? aiMode.toUpperCase() : 'LIVE') : 'OFFLINE'}
              </span>
            </div>
            <p className="text-[11px] text-slate-400 font-medium hidden sm:block truncate">
              Interactive Notes, Lecture PPTs, AI Assistant, Quizzes & Similar Videos
            </p>
          </div>
        </div>

        {/* Center: Lecture Selector */}
        {activeLecture && lectures.length > 0 && (
          <div className="flex-1 max-w-md hidden md:flex items-center gap-2">
            <div className="relative w-full">
              <select
                value={activeLecture.id}
                aria-label="Select lecture"
                onChange={(e) => {
                  const found = lectures.find((l) => l.id === e.target.value);
                  if (found) onSelectLecture(found);
                }}
                className="w-full bg-slate-800/90 border border-slate-700/80 rounded-xl px-3.5 py-2 text-xs sm:text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/40 focus:border-indigo-500 transition-all font-medium appearance-none cursor-pointer pr-9 shadow-inner"
              >
                {lectures.map((lec) => (
                  <option key={lec.id} value={lec.id} className="bg-slate-800 text-slate-200">
                    {lec.type === 'pdf' ? '📄 ' : '🎧 '} {lec.courseCode}: {lec.title}
                  </option>
                ))}
              </select>
              <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-slate-400">
                <Layers className="w-4 h-4" />
              </div>
            </div>

            {!activeLecture.isDemo && (
              <button
                onClick={() => onDeleteLecture(activeLecture)}
                title="Delete uploaded lecture"
                className="p-2 rounded-xl bg-slate-800 hover:bg-rose-500/20 text-slate-400 hover:text-rose-400 border border-slate-700/80 hover:border-rose-500/30 transition-colors"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            )}
          </div>
        )}

        {/* Right: Upload Button */}
        <button
          onClick={onOpenUpload}
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-indigo-600 to-indigo-500 hover:from-indigo-500 hover:to-indigo-400 text-white text-xs sm:text-sm font-semibold shadow-md shadow-indigo-600/25 transition-all active:scale-95 flex-shrink-0"
        >
          <Upload className="w-4 h-4" />
          <span>Upload Lecture</span>
        </button>
      </div>

      {/* Mobile lecture selector */}
      {activeLecture && lectures.length > 0 && (
        <div className="md:hidden px-4 pb-3 flex items-center gap-2">
          <select
            value={activeLecture.id}
            aria-label="Select lecture mobile"
            onChange={(e) => {
              const found = lectures.find((l) => l.id === e.target.value);
              if (found) onSelectLecture(found);
            }}
            className="flex-1 bg-slate-800/90 border border-slate-700/80 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/40"
          >
            {lectures.map((lec) => (
              <option key={lec.id} value={lec.id} className="bg-slate-800">
                {lec.courseCode}: {lec.title}
              </option>
            ))}
          </select>
          {!activeLecture.isDemo && (
            <button
              onClick={() => onDeleteLecture(activeLecture)}
              className="p-2 rounded-xl bg-slate-800 text-rose-400 border border-slate-700/80"
              aria-label="Delete uploaded lecture"
            >
              <Trash2 className="w-4 h-4" />
            </button>
          )}
        </div>
      )}
    </header>
  );
};
