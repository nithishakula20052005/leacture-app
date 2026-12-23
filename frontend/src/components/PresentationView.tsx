import React, { useState, useEffect } from 'react';
import {
  ChevronLeft,
  ChevronRight,
  Maximize2,
  Minimize2,
  Download,
  Copy,
  Check,
  Palette,
  FileText,
  Mic,
  ExternalLink,
  Plus,
  Trash2,
  Save,
  X,
} from 'lucide-react';
import { PresentationSlide, Citation, Lecture } from '../types';
import { api } from '../services/api';

interface PresentationViewProps {
  lecture: Lecture;
  onLectureUpdated: (updated: Lecture) => void;
  onCitationClick: (citation: Citation) => void;
}

type DeckTheme = 'indigo' | 'emerald' | 'slate' | 'academic';

const THEME_STYLES: Record<DeckTheme, { bg: string; accent: string; text: string; muted: string; card: string; label: string }> = {
  indigo: {
    bg: 'bg-gradient-to-br from-slate-950 via-indigo-950/90 to-slate-900 border-indigo-500/30',
    accent: 'text-indigo-400',
    text: 'text-white',
    muted: 'text-slate-300',
    card: 'bg-indigo-500/10 border-indigo-500/30 text-indigo-100',
    label: 'Indigo',
  },
  emerald: {
    bg: 'bg-gradient-to-br from-slate-950 via-emerald-950/80 to-slate-900 border-emerald-500/30',
    accent: 'text-emerald-400',
    text: 'text-white',
    muted: 'text-emerald-100/80',
    card: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-100',
    label: 'Emerald',
  },
  slate: {
    bg: 'bg-gradient-to-br from-slate-900 via-slate-900 to-slate-950 border-sky-500/30',
    accent: 'text-sky-400',
    text: 'text-white',
    muted: 'text-slate-300',
    card: 'bg-sky-500/10 border-sky-500/30 text-sky-100',
    label: 'Slate',
  },
  academic: {
    bg: 'bg-gradient-to-br from-slate-50 via-white to-indigo-50 border-indigo-200',
    accent: 'text-indigo-700',
    text: 'text-slate-900',
    muted: 'text-slate-600',
    card: 'bg-indigo-50 border-indigo-200 text-indigo-900',
    label: 'Academic',
  },
};

export const PresentationView: React.FC<PresentationViewProps> = ({
  lecture,
  onLectureUpdated,
  onCitationClick,
}) => {
  const [slides, setSlides] = useState<PresentationSlide[]>(lecture.presentationSlides || []);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [theme, setTheme] = useState<DeckTheme>('indigo');
  const [showSpeakerNotes, setShowSpeakerNotes] = useState(true);
  const [copiedMd, setCopiedMd] = useState(false);
  const [saving, setSaving] = useState(false);
  const [isAdding, setIsAdding] = useState(false);
  const [newTitle, setNewTitle] = useState('');
  const [newSubtitle, setNewSubtitle] = useState('');
  const [newBullets, setNewBullets] = useState('');
  const [newTakeaway, setNewTakeaway] = useState('');

  useEffect(() => {
    setSlides(lecture.presentationSlides || []);
    setCurrentIdx(0);
  }, [lecture.id, lecture.presentationSlides]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (isAdding) return;
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.key === 'ArrowRight') {
        setCurrentIdx((i) => Math.min(slides.length - 1, i + 1));
      } else if (e.key === 'ArrowLeft') {
        setCurrentIdx((i) => Math.max(0, i - 1));
      } else if (e.key === 'Escape' && isFullscreen) {
        setIsFullscreen(false);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [slides.length, isFullscreen, isAdding]);

  const currentSlide = slides[currentIdx] || slides[0];
  const palette = THEME_STYLES[theme];

  const persistSlides = async (nextSlides: PresentationSlide[]) => {
    setSlides(nextSlides);
    setSaving(true);
    try {
      const updated = await api.saveSlides(lecture.id, nextSlides);
      onLectureUpdated(updated);
    } catch {
      // Keep local edits visible
    } finally {
      setSaving(false);
    }
  };

  const handleAddSlide = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    const bullets = newBullets
      .split('\n')
      .map((l) => l.trim())
      .filter(Boolean);

    const added: PresentationSlide = {
      id: `ps-custom-${Date.now()}`,
      slideNumber: slides.length + 1,
      title: newTitle.trim(),
      subtitle: newSubtitle.trim() || `Added slide for ${lecture.courseCode}`,
      bullets: bullets.length > 0 ? bullets : ['Key concept summary point'],
      keyTakeaway: newTakeaway.trim() || newTitle.trim(),
      timestampRef: lecture.type === 'pdf' ? 'Slide 1' : '00:00',
      citation: {
        type: lecture.type === 'pdf' ? 'page' : 'timestamp',
        value: lecture.type === 'pdf' ? 1 : 0,
        label: lecture.type === 'pdf' ? 'Slide 1' : '00:00',
      },
      speakerNotes: 'Custom slide added in LearnEasy.',
      layout: 'standard',
    };

    const next = [...slides, added];
    await persistSlides(next);
    setCurrentIdx(next.length - 1);
    setNewTitle('');
    setNewSubtitle('');
    setNewBullets('');
    setNewTakeaway('');
    setIsAdding(false);
  };

  const handleDeleteCurrent = async () => {
    if (slides.length <= 1 || !currentSlide) return;
    const next = slides
      .filter((s) => s.id !== currentSlide.id)
      .map((s, idx) => ({ ...s, slideNumber: idx + 1 }));
    await persistSlides(next);
    setCurrentIdx((prev) => Math.max(0, Math.min(prev, next.length - 1)));
  };

  const handleCopyMarkdownDeck = () => {
    const md = slides
      .map(
        (s, i) =>
          `## Slide ${i + 1}: ${s.title}\n${s.subtitle ? `*${s.subtitle}*\n` : ''}\n${s.bullets
            .map((b) => `- ${b}`)
            .join('\n')}\n\n> **Takeaway:** ${s.keyTakeaway}\n`,
      )
      .join('\n---\n\n');
    navigator.clipboard.writeText(md);
    setCopiedMd(true);
    setTimeout(() => setCopiedMd(false), 1800);
  };

  const handleDownloadHtml = () => {
    const html = `<!doctype html><html><head><meta charset="utf-8"><title>${lecture.title} - LearnEasy Deck</title><style>body{font-family:system-ui,sans-serif;background:#0f172a;color:#f1f5f9;margin:0;padding:32px}.slide{background:#1e293b;border:1px solid #334155;border-radius:16px;padding:40px;max-width:960px;margin:0 auto 28px;page-break-after:always}h1{margin:0 0 8px;color:#fff}p.sub{color:#94a3b8;margin:0 0 24px}li{margin:10px 0;font-size:18px}.tk{margin-top:24px;padding:14px 18px;border-left:4px solid #6366f1;background:#0f172a;border-radius:8px}</style></head><body>${slides
      .map(
        (s, i) =>
          `<div class="slide"><small style="color:#818cf8;font-weight:700">SLIDE ${i + 1} / ${slides.length}</small><h1>${s.title}</h1><p class="sub">${s.subtitle || ''}</p><ul>${s.bullets
            .map((b) => `<li>${b}</li>`)
            .join('')}</ul><div class="tk"><strong>Key Takeaway:</strong> ${s.keyTakeaway}</div></div>`,
      )
      .join('')}</body></html>`;
    const blob = new Blob([html], { type: 'text/html' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${lecture.courseCode.replace(/\s+/g, '_')}_Deck.html`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!currentSlide) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-10 text-center text-slate-400">
        No slides generated yet.
      </div>
    );
  }

  return (
    <div className={isFullscreen ? 'fixed inset-0 z-50 bg-slate-950 p-4 sm:p-8 flex flex-col gap-4 overflow-auto' : 'space-y-5'}>
      {/* Toolbar */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3 shadow-xl">
        <div className="flex items-center gap-2 flex-wrap">
          <div className="flex items-center gap-1.5 text-xs text-slate-400 mr-1">
            <Palette className="w-3.5 h-3.5 text-indigo-400" />
            <span className="hidden sm:inline">Theme:</span>
          </div>
          {(Object.keys(THEME_STYLES) as DeckTheme[]).map((t) => (
            <button
              key={t}
              onClick={() => setTheme(t)}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold transition-all border ${
                theme === t
                  ? 'bg-indigo-600 text-white border-indigo-500'
                  : 'bg-slate-800/80 text-slate-300 border-slate-700 hover:border-slate-500'
              }`}
            >
              {THEME_STYLES[t].label}
            </button>
          ))}
          {saving && (
            <span className="text-[11px] text-emerald-400 font-mono inline-flex items-center gap-1 ml-2">
              <Save className="w-3 h-3" /> Saving...
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setIsAdding(true)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-colors"
          >
            <Plus className="w-3.5 h-3.5 text-emerald-400" />
            Add Slide
          </button>

          <button
            onClick={handleCopyMarkdownDeck}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-colors"
          >
            {copiedMd ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            {copiedMd ? 'Copied' : 'Copy MD'}
          </button>

          <button
            onClick={handleDownloadHtml}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-colors"
          >
            <FileText className="w-3.5 h-3.5 text-sky-400" />
            HTML
          </button>

          <a
            href={api.getPptxDownloadUrl(lecture.id, theme)}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-md shadow-indigo-600/25 transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            Download .PPTX
          </a>

          <button
            onClick={() => setIsFullscreen((f) => !f)}
            className="p-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition-colors"
            title={isFullscreen ? 'Exit fullscreen' : 'Fullscreen present'}
          >
            {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {/* 16:9 Slide Stage */}
      <div
        className={`relative w-full aspect-[16/9] max-h-[620px] mx-auto rounded-3xl border shadow-2xl overflow-hidden flex flex-col justify-between p-6 sm:p-10 lg:p-14 transition-all ${palette.bg}`}
      >
        {/* Top stripe */}
        <div className="flex items-center justify-between gap-2 text-[11px] font-mono uppercase tracking-widest">
          <span className={`${palette.accent} font-bold`}>
            LearnEasy • {lecture.courseCode}
          </span>
          <div className="flex items-center gap-3">
            {(currentSlide.citation || currentSlide.timestampRef) && (
              <button
                onClick={() =>
                  onCitationClick(
                    currentSlide.citation || {
                      type: lecture.type === 'pdf' ? 'page' : 'timestamp',
                      value: 0,
                      label: currentSlide.timestampRef || 'Source',
                    },
                  )
                }
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-black/20 hover:bg-black/30 border border-current/20 font-semibold transition-colors"
              >
                <span className={palette.accent}>{currentSlide.timestampRef || currentSlide.citation?.label}</span>
                <ExternalLink className={`w-3 h-3 ${palette.accent}`} />
              </button>
            )}
            <span className={palette.muted}>
              {currentIdx + 1} / {slides.length}
            </span>
          </div>
        </div>

        {/* Center content */}
        <div className="my-auto py-4 space-y-4 sm:space-y-6">
          <div>
            <h2 className={`text-xl sm:text-3xl lg:text-4xl font-extrabold leading-tight ${palette.text}`}>
              {currentSlide.title}
            </h2>
            {currentSlide.subtitle && (
              <p className={`mt-1.5 text-xs sm:text-base font-medium ${palette.muted}`}>
                {currentSlide.subtitle}
              </p>
            )}
          </div>

          <ul className="space-y-2 sm:space-y-3.5 max-w-4xl">
            {currentSlide.bullets.map((b, i) => (
              <li key={i} className={`flex items-start gap-3 text-xs sm:text-base lg:text-lg leading-snug ${palette.text}`}>
                <span className={`${palette.accent} font-bold mt-0.5`}>▸</span>
                <span>{b}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Bottom key takeaway banner */}
        <div className={`rounded-2xl border px-4 py-3 text-xs sm:text-sm font-medium ${palette.card}`}>
          <span className={`font-bold uppercase tracking-wider text-[10px] mr-2 ${palette.accent}`}>
            Key Takeaway
          </span>
          {currentSlide.keyTakeaway}
        </div>
      </div>

      {/* Navigation & Speaker Notes */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <button
            onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
            disabled={currentIdx === 0}
            className="inline-flex items-center gap-1 px-4 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 disabled:opacity-40 text-slate-200 text-xs font-semibold border border-slate-800 transition-colors"
          >
            <ChevronLeft className="w-4 h-4" /> Prev
          </button>
          <button
            onClick={() => setCurrentIdx((i) => Math.min(slides.length - 1, i + 1))}
            disabled={currentIdx >= slides.length - 1}
            className="inline-flex items-center gap-1 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white text-xs font-semibold shadow-md shadow-indigo-600/20 transition-colors"
          >
            Next <ChevronRight className="w-4 h-4" />
          </button>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => setShowSpeakerNotes((v) => !v)}
            className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              showSpeakerNotes
                ? 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30'
                : 'bg-slate-900 text-slate-400 border-slate-800 hover:text-slate-200'
            }`}
          >
            <Mic className="w-3.5 h-3.5" />
            Speaker Notes
          </button>
          {slides.length > 1 && (
            <button
              onClick={handleDeleteCurrent}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-900 hover:bg-rose-500/15 text-slate-400 hover:text-rose-400 border border-slate-800 hover:border-rose-500/30 text-xs font-semibold transition-colors"
              title="Delete current slide"
            >
              <Trash2 className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>

      {showSpeakerNotes && currentSlide.speakerNotes && (
        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 text-xs sm:text-sm text-slate-300 leading-relaxed">
          <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-indigo-400 block mb-1">
            Speaker Notes — Slide {currentIdx + 1}
          </span>
          {currentSlide.speakerNotes}
        </div>
      )}

      {/* Slide Strip Thumbnails */}
      <div className="flex gap-2.5 overflow-x-auto pb-2">
        {slides.map((s, idx) => (
          <button
            key={s.id}
            onClick={() => setCurrentIdx(idx)}
            className={`flex-shrink-0 w-44 text-left p-3 rounded-xl border transition-all ${
              idx === currentIdx
                ? 'bg-indigo-600/20 border-indigo-500 text-white shadow-md shadow-indigo-600/15'
                : 'bg-slate-900/80 border-slate-800 text-slate-400 hover:border-slate-600 hover:text-slate-200'
            }`}
          >
            <div className="text-[10px] font-mono text-indigo-400 mb-1">
              Slide {idx + 1}
            </div>
            <p className="text-xs font-semibold line-clamp-2">{s.title}</p>
          </button>
        ))}
      </div>

      {/* Add Slide Modal */}
      {isAdding && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm"
          onClick={() => setIsAdding(false)}
        >
          <form
            onSubmit={handleAddSlide}
            onClick={(e) => e.stopPropagation()}
            className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-md p-6 space-y-4 shadow-2xl"
          >
            <div className="flex items-center justify-between">
              <h4 className="text-base font-bold text-white">Add Presentation Slide</h4>
              <button
                type="button"
                onClick={() => setIsAdding(false)}
                className="text-slate-400 hover:text-white"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <input
              type="text"
              required
              placeholder="Slide title"
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-indigo-500/40"
            />
            <input
              type="text"
              placeholder="Subtitle (optional)"
              value={newSubtitle}
              onChange={(e) => setNewSubtitle(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-indigo-500/40"
            />
            <textarea
              rows={4}
              placeholder="Bullet points (one per line)"
              value={newBullets}
              onChange={(e) => setNewBullets(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-indigo-500/40"
            />
            <input
              type="text"
              placeholder="Key takeaway"
              value={newTakeaway}
              onChange={(e) => setNewTakeaway(e.target.value)}
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3.5 py-2.5 text-sm text-white focus:outline-none focus:ring-2 focus:ring-indigo-500/40"
            />
            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => setIsAdding(false)}
                className="px-4 py-2 text-xs font-semibold text-slate-400 hover:text-white"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold"
              >
                Save Slide
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
