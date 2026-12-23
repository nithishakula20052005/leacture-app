import React, { useRef, useState, useEffect } from 'react';
import {
  X,
  Play,
  Pause,
  Copy,
  Check,
  MessageSquare,
  FileText,
  Headphones,
  Clock,
  ExternalLink,
} from 'lucide-react';
import { Citation, Lecture } from '../types';

interface SourceCitationModalProps {
  citation: Citation | null;
  lecture: Lecture;
  onClose: () => void;
  onAskAI?: (prompt: string) => void;
}

export const SourceCitationModal: React.FC<SourceCitationModalProps> = ({
  citation,
  lecture,
  onClose,
  onAskAI,
}) => {
  const [isPlayingSnippet, setIsPlayingSnippet] = useState(false);
  const [copied, setCopied] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => {
    setIsPlayingSnippet(false);
    if (audioRef.current) {
      audioRef.current.pause();
    }
  }, [citation]);

  if (!citation) return null;

  const isPage = citation.type === 'page';

  const segment = !isPage
    ? lecture.transcript?.find(
        (t) => citation.value >= t.startTime - 10 && citation.value <= t.endTime + 10,
      ) || lecture.transcript?.[0]
    : null;

  const slide = isPage
    ? lecture.slides?.find((s) => s.pageNumber === Math.round(citation.value)) ||
      lecture.slides?.[0]
    : null;

  const quoteText = isPage
    ? slide?.extractedText || citation.snippet || 'No excerpt available for this slide.'
    : segment?.text || citation.snippet || 'No transcript excerpt available for this timestamp.';

  const canPlayAudio = !isPage && !!lecture.mediaUrl && /\.(mp3|wav|m4a|ogg|flac)$/i.test(lecture.mediaUrl);

  const toggleSnippetPlay = () => {
    if (!audioRef.current) return;
    if (isPlayingSnippet) {
      audioRef.current.pause();
      setIsPlayingSnippet(false);
    } else {
      audioRef.current.currentTime = Math.max(0, citation.value);
      audioRef.current
        .play()
        .then(() => setIsPlayingSnippet(true))
        .catch(() => setIsPlayingSnippet(false));
    }
  };

  const handleCopyQuote = () => {
    const label = isPage ? `Slide ${Math.round(citation.value)}` : citation.label;
    navigator.clipboard.writeText(`[${lecture.courseCode} - ${label}]\n"${quoteText}"`);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleAskAI = () => {
    if (!onAskAI) return;
    const prompt = isPage
      ? `Explain what is covered on Slide ${Math.round(citation.value)} regarding ${slide?.title || 'this topic'}.`
      : `Explain what the lecturer said around ${citation.label} in detail.`;
    onAskAI(prompt);
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="bg-slate-900 border border-indigo-500/30 rounded-2xl w-full max-w-xl shadow-2xl overflow-hidden relative"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="absolute -top-16 -right-16 w-40 h-40 bg-indigo-600/20 rounded-full blur-3xl pointer-events-none" />

        {canPlayAudio && (
          <audio
            ref={audioRef}
            src={lecture.mediaUrl}
            onEnded={() => setIsPlayingSnippet(false)}
          />
        )}

        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center text-indigo-400">
              {isPage ? <FileText className="w-5 h-5" /> : <Headphones className="w-5 h-5" />}
            </div>
            <div>
              <h3 className="text-sm sm:text-base font-bold text-white flex items-center gap-2">
                Source Verification
                <span className="px-2 py-0.5 rounded-full text-[11px] font-mono bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                  {citation.label}
                </span>
              </h3>
              <p className="text-xs text-slate-400">
                {lecture.courseCode} • {lecture.title}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition-colors"
            aria-label="Close source modal"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 space-y-4">
          {isPage && slide && (
            <div
              className="rounded-xl p-4 border border-slate-700/80"
              style={{ backgroundColor: slide.thumbnailColor || '#1e1b4b' }}
            >
              <div className="flex items-center justify-between text-[11px] font-mono text-indigo-200/80 mb-1">
                <span>SLIDE {slide.pageNumber}</span>
                {slide.hasOcr && <span>OCR ANALYZED</span>}
              </div>
              <h4 className="text-base font-bold text-white">{slide.title}</h4>
              {slide.bullets.length > 0 && (
                <ul className="mt-2 space-y-1 text-xs text-indigo-100/90 list-disc list-inside">
                  {slide.bullets.slice(0, 4).map((b, i) => (
                    <li key={i}>{b}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          <div className="bg-slate-950/70 border border-slate-800 rounded-xl p-4 space-y-2">
            <div className="flex items-center justify-between text-[11px] font-mono text-slate-400">
              <span className="flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5 text-indigo-400" />
                {isPage ? `Extracted text from Slide ${Math.round(citation.value)}` : `Transcript around ${citation.label}`}
              </span>
              {segment?.speaker && <span>{segment.speaker}</span>}
            </div>
            <p className="text-sm text-slate-200 leading-relaxed">&ldquo;{quoteText}&rdquo;</p>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <div className="flex items-center gap-2">
              {canPlayAudio && (
                <button
                  onClick={toggleSnippetPlay}
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-300 border border-indigo-500/30 text-xs font-semibold transition-colors"
                >
                  {isPlayingSnippet ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                  {isPlayingSnippet ? 'Pause Audio' : 'Play Snippet'}
                </button>
              )}
              {lecture.sourceUrl && (
                <a
                  href={lecture.sourceUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 text-xs font-semibold transition-colors"
                >
                  <ExternalLink className="w-3.5 h-3.5" />
                  Open Source
                </a>
              )}
              <button
                onClick={handleCopyQuote}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 text-xs font-semibold transition-colors"
              >
                {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                {copied ? 'Copied' : 'Copy Quote'}
              </button>
            </div>

            {onAskAI && (
              <button
                onClick={handleAskAI}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-md shadow-indigo-600/25 transition-colors"
              >
                <MessageSquare className="w-3.5 h-3.5" />
                Ask AI About This
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
