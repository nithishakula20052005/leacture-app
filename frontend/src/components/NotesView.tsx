import React, { useState } from 'react';
import {
  Search,
  Download,
  ExternalLink,
  CheckSquare,
  Square,
  Lightbulb,
  CheckCircle2,
  MessageSquare,
  Bookmark,
  Clock,
  FileText,
  FunctionSquare,
  Sparkles,
} from 'lucide-react';
import { Lecture, Citation, UserProgress } from '../types';
import { api } from '../services/api';

interface NotesViewProps {
  lecture: Lecture;
  progress: UserProgress;
  onSaveProgress: (next: UserProgress) => void;
  onCitationClick: (citation: Citation) => void;
  onAskAI: (prompt: string) => void;
}

export const NotesView: React.FC<NotesViewProps> = ({
  lecture,
  progress,
  onSaveProgress,
  onCitationClick,
  onAskAI,
}) => {
  const { notes } = lecture;
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedTag, setSelectedTag] = useState<string>('all');
  const [subTab, setSubTab] = useState<'all' | 'formulas' | 'checklist'>('all');
  const [showEli5, setShowEli5] = useState<Record<string, boolean>>({});
  const [editingTopicId, setEditingTopicId] = useState<string | null>(null);
  const [noteDraft, setNoteDraft] = useState('');
  const [selectedFormulaTerm, setSelectedFormulaTerm] = useState<Record<string, string>>({});

  const tags = Array.from(new Set(notes.topics.map((t) => t.tag).filter(Boolean) as string[]));

  const understood = progress.understoodTopics || {};
  const marginNotes = progress.marginNotes || {};
  const checklistState = progress.checklistState || {};
  const miniQuizAnswers = progress.miniQuizAnswers || {};

  const filteredTopics = notes.topics.filter((t) => {
    const q = searchQuery.toLowerCase();
    const matchesSearch =
      !q ||
      t.title.toLowerCase().includes(q) ||
      t.summary.toLowerCase().includes(q) ||
      t.bullets.some((b) => b.toLowerCase().includes(q));
    const matchesTag = selectedTag === 'all' || t.tag === selectedTag;
    return matchesSearch && matchesTag;
  });

  const masteredCount = notes.topics.filter((t) => understood[t.id]).length;
  const masteredPct = notes.topics.length ? Math.round((masteredCount / notes.topics.length) * 100) : 0;

  const isChecklistDone = (id: string, defaultDone: boolean) =>
    checklistState[id] !== undefined ? checklistState[id] : defaultDone;

  const toggleUnderstood = (topicId: string) => {
    onSaveProgress({
      ...progress,
      understoodTopics: { ...understood, [topicId]: !understood[topicId] },
    });
  };

  const toggleChecklist = (id: string, defaultDone: boolean) => {
    onSaveProgress({
      ...progress,
      checklistState: { ...checklistState, [id]: !isChecklistDone(id, defaultDone) },
    });
  };

  const saveMarginNote = (topicId: string) => {
    onSaveProgress({
      ...progress,
      marginNotes: { ...marginNotes, [topicId]: noteDraft.trim() },
    });
    setEditingTopicId(null);
    setNoteDraft('');
  };

  const selectMiniQuiz = (topicId: string, idx: number) => {
    onSaveProgress({
      ...progress,
      miniQuizAnswers: { ...miniQuizAnswers, [topicId]: idx },
    });
  };

  const CitationPill: React.FC<{ citation: Citation }> = ({ citation }) => (
    <button
      onClick={() => onCitationClick(citation)}
      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-indigo-500/15 hover:bg-indigo-500/30 text-indigo-300 border border-indigo-500/30 text-[11px] font-mono font-semibold transition-colors whitespace-nowrap"
    >
      {citation.type === 'page' ? <FileText className="w-3 h-3" /> : <Clock className="w-3 h-3" />}
      {citation.label}
      <ExternalLink className="w-2.5 h-2.5 opacity-70" />
    </button>
  );

  return (
    <div className="space-y-6">
      {/* Overview Card + Progress */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div className="space-y-1.5 max-w-3xl">
            <div className="flex items-center gap-2 flex-wrap">
              <span className="px-2.5 py-0.5 rounded-full text-[10px] font-mono font-bold uppercase tracking-wider bg-indigo-500/15 text-indigo-300 border border-indigo-500/30">
                {lecture.courseCode}
              </span>
              <span className="text-xs text-slate-400">{lecture.instructor}</span>
              <span className="text-xs text-slate-500">• {lecture.fileSize}</span>
            </div>
            <h2 className="text-xl sm:text-2xl font-extrabold text-white">{lecture.title}</h2>
            <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
              {notes.overview.replace(/\*\*/g, '')}
            </p>
          </div>

          <a
            href={api.getNotesDownloadUrl(lecture.id)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-colors flex-shrink-0"
          >
            <Download className="w-3.5 h-3.5 text-indigo-400" />
            Export .MD
          </a>
        </div>

        {/* Mastery bar */}
        <div className="space-y-1.5">
          <div className="flex justify-between text-xs font-mono">
            <span className="text-slate-400">Study Mastery Progress</span>
            <span className="text-emerald-400 font-bold">
              {masteredCount} / {notes.topics.length} topics ({masteredPct}%)
            </span>
          </div>
          <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-indigo-500 to-emerald-400 transition-all duration-300"
              style={{ width: `${masteredPct}%` }}
            />
          </div>
        </div>

        {/* Key Takeaways */}
        <div className="bg-slate-950/60 border border-slate-800/80 rounded-xl p-4">
          <div className="flex items-center gap-1.5 text-[11px] font-mono uppercase tracking-wider text-indigo-400 font-bold mb-2">
            <Sparkles className="w-3.5 h-3.5" /> Key Takeaways
          </div>
          <ul className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs text-slate-300">
            {notes.keyTakeaways.map((tk, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 flex-shrink-0 mt-0.5" />
                <span>{tk}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Filter & Sub-tab Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div className="flex items-center gap-1.5 bg-slate-900 p-1 rounded-xl border border-slate-800 w-fit">
          {[
            { id: 'all', label: `Topics (${notes.topics.length})` },
            { id: 'formulas', label: `Formulas (${notes.formulas?.length || 0})` },
            { id: 'checklist', label: `Checklist (${notes.checklist.length})` },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setSubTab(tab.id as 'all' | 'formulas' | 'checklist')}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                subTab === tab.id
                  ? 'bg-indigo-600 text-white'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {subTab === 'all' && (
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search notes..."
                className="bg-slate-900 border border-slate-800 rounded-xl pl-8 pr-3 py-1.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/40"
              />
            </div>
            {tags.length > 0 && (
              <select
                value={selectedTag}
                onChange={(e) => setSelectedTag(e.target.value)}
                className="bg-slate-900 border border-slate-800 rounded-xl px-3 py-1.5 text-xs text-slate-300 focus:outline-none"
              >
                <option value="all">All Tags</option>
                {tags.map((tag) => (
                  <option key={tag} value={tag}>
                    {tag}
                  </option>
                ))}
              </select>
            )}
          </div>
        )}
      </div>

      {/* Topics View */}
      {subTab === 'all' && (
        <div className="space-y-4">
          {filteredTopics.map((topic) => {
            const isMastered = !!understood[topic.id];
            const eli5Open = !!showEli5[topic.id];
            const savedNote = marginNotes[topic.id] || '';
            const mqPicked = miniQuizAnswers[topic.id];

            return (
              <div
                key={topic.id}
                className={`bg-slate-900/90 border rounded-2xl p-5 sm:p-6 space-y-4 shadow-lg transition-all ${
                  isMastered ? 'border-emerald-500/35' : 'border-slate-800'
                }`}
              >
                {/* Topic Header */}
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      {topic.tag && (
                        <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-indigo-300 border border-slate-700">
                          {topic.tag}
                        </span>
                      )}
                      {topic.readTime && (
                        <span className="text-[11px] text-slate-500">{topic.readTime}</span>
                      )}
                    </div>
                    <h3 className="text-base sm:text-lg font-bold text-white">{topic.title}</h3>
                    <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">{topic.summary}</p>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <CitationPill citation={topic.citation} />
                    <button
                      onClick={() => toggleUnderstood(topic.id)}
                      className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition-colors ${
                        isMastered
                          ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35'
                          : 'bg-slate-800 text-slate-400 border-slate-700 hover:text-emerald-300'
                      }`}
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      {isMastered ? 'Got it!' : 'Mark Done'}
                    </button>
                  </div>
                </div>

                {/* Bullets */}
                <ul className="space-y-1.5 text-xs sm:text-sm text-slate-200 pl-1">
                  {topic.bullets.map((b, i) => (
                    <li key={i} className="flex items-start gap-2.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-indigo-400 mt-2 flex-shrink-0" />
                      <span>{b}</span>
                    </li>
                  ))}
                </ul>

                {/* Interactive Action Row */}
                <div className="flex flex-wrap items-center gap-2 pt-1">
                  {topic.eli5Explanation && (
                    <button
                      onClick={() => setShowEli5((p) => ({ ...p, [topic.id]: !p[topic.id] }))}
                      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
                        eli5Open
                          ? 'bg-amber-500/20 text-amber-200 border-amber-500/40'
                          : 'bg-slate-800/80 text-amber-300 border-slate-700 hover:bg-amber-500/10'
                      }`}
                    >
                      <Lightbulb className="w-3.5 h-3.5" />
                      {eli5Open ? 'Hide Analogy' : 'Explain Like I’m 5'}
                    </button>
                  )}

                  <button
                    onClick={() => {
                      setEditingTopicId(topic.id);
                      setNoteDraft(savedNote);
                    }}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800/80 hover:bg-slate-700 text-slate-300 border border-slate-700 text-xs font-semibold transition-colors"
                  >
                    <Bookmark className="w-3.5 h-3.5 text-sky-400" />
                    {savedNote ? 'Edit Margin Note' : 'Add Margin Note'}
                  </button>

                  <button
                    onClick={() => onAskAI(`Explain "${topic.title}" in simple steps with examples.`)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800/80 hover:bg-indigo-500/20 text-indigo-300 border border-slate-700 hover:border-indigo-500/40 text-xs font-semibold transition-colors"
                  >
                    <MessageSquare className="w-3.5 h-3.5" />
                    Ask AI Deeper
                  </button>
                </div>

                {/* ELI5 Callout */}
                {eli5Open && topic.eli5Explanation && (
                  <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-xs sm:text-sm text-amber-100 leading-relaxed">
                    <strong className="text-amber-300">Simple Analogy: </strong>
                    {topic.eli5Explanation}
                  </div>
                )}

                {/* Personal Margin Note Editor / Display */}
                {editingTopicId === topic.id ? (
                  <div className="p-3 rounded-xl bg-slate-950/70 border border-sky-500/30 space-y-2">
                    <textarea
                      rows={2}
                      value={noteDraft}
                      onChange={(e) => setNoteDraft(e.target.value)}
                      placeholder="Write your personal study reminder..."
                      className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-100 focus:outline-none focus:ring-2 focus:ring-sky-500/40"
                    />
                    <div className="flex justify-end gap-2">
                      <button
                        onClick={() => setEditingTopicId(null)}
                        className="px-3 py-1 text-xs text-slate-400 hover:text-white"
                      >
                        Cancel
                      </button>
                      <button
                        onClick={() => saveMarginNote(topic.id)}
                        className="px-3 py-1 rounded-lg bg-sky-600 hover:bg-sky-500 text-white text-xs font-semibold"
                      >
                        Save Note
                      </button>
                    </div>
                  </div>
                ) : (
                  savedNote && (
                    <div className="p-3 rounded-xl bg-sky-500/10 border border-sky-500/25 text-xs text-sky-100">
                      <span className="font-mono text-[10px] uppercase font-bold text-sky-300 mr-2">
                        Your Note:
                      </span>
                      {savedNote}
                    </div>
                  )
                )}

                {/* Quick Mini-Quiz */}
                {topic.miniQuiz && (
                  <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2.5">
                    <p className="text-xs font-semibold text-indigo-300">
                      Quick Check: <span className="text-slate-100 font-normal">{topic.miniQuiz.question}</span>
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {topic.miniQuiz.options.map((opt, idx) => {
                        const isPicked = mqPicked === idx;
                        const isRight = idx === topic.miniQuiz!.answer;
                        let style = 'bg-slate-800/80 border-slate-700 text-slate-300 hover:border-indigo-500/40';
                        if (mqPicked !== undefined) {
                          if (isRight) style = 'bg-emerald-500/20 border-emerald-500/50 text-emerald-200';
                          else if (isPicked) style = 'bg-rose-500/20 border-rose-500/50 text-rose-200';
                        }
                        return (
                          <button
                            key={idx}
                            onClick={() => selectMiniQuiz(topic.id, idx)}
                            className={`px-3 py-1.5 rounded-lg border text-xs transition-colors ${style}`}
                          >
                            {opt}
                          </button>
                        );
                      })}
                    </div>
                    {mqPicked !== undefined && (
                      <p className="text-[11px] text-slate-400">
                        {mqPicked === topic.miniQuiz.answer ? '✅ ' : '💡 '}
                        {topic.miniQuiz.explanation}
                      </p>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Formulas Explorer */}
      {subTab === 'formulas' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {!notes.formulas || notes.formulas.length === 0 ? (
            <div className="col-span-full bg-slate-900 border border-slate-800 rounded-2xl p-8 text-center text-slate-400 text-sm">
              No formulas extracted for this lecture.
            </div>
          ) : (
            notes.formulas.map((f, idx) => {
              const activeTerm = selectedFormulaTerm[f.name];
              const activeDef = f.breakdown?.find((b) => b.term === activeTerm);
              return (
                <div
                  key={idx}
                  className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 space-y-3 shadow-lg"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <FunctionSquare className="w-4 h-4 text-indigo-400" />
                      <h4 className="text-sm font-bold text-white">{f.name}</h4>
                    </div>
                    <CitationPill citation={f.citation} />
                  </div>
                  <div className="p-3.5 rounded-xl bg-slate-950 border border-indigo-500/25 font-mono text-sm text-indigo-200 overflow-x-auto">
                    {f.formula}
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed">{f.explanation}</p>
                  {f.breakdown && f.breakdown.length > 0 && (
                    <div className="space-y-2 pt-1">
                      <div className="flex flex-wrap gap-1.5">
                        {f.breakdown.map((b) => (
                          <button
                            key={b.term}
                            onClick={() =>
                              setSelectedFormulaTerm((p) => ({
                                ...p,
                                [f.name]: p[f.name] === b.term ? '' : b.term,
                              }))
                            }
                            className={`px-2.5 py-1 rounded-lg font-mono text-[11px] border transition-colors ${
                              activeTerm === b.term
                                ? 'bg-indigo-600 text-white border-indigo-500'
                                : 'bg-slate-800 text-indigo-300 border-slate-700 hover:border-indigo-500/40'
                            }`}
                          >
                            {b.term}
                          </button>
                        ))}
                      </div>
                      {activeDef && (
                        <div className="p-2.5 rounded-lg bg-indigo-500/10 border border-indigo-500/25 text-xs text-indigo-100">
                          <span className="font-mono font-bold text-indigo-300">{activeDef.term}:</span>{' '}
                          {activeDef.meaning}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      )}

      {/* Study Checklist */}
      {subTab === 'checklist' && (
        <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 space-y-3 shadow-lg">
          {notes.checklist.map((item) => {
            const done = isChecklistDone(item.id, item.done);
            return (
              <div
                key={item.id}
                className="flex items-center justify-between gap-3 p-3 rounded-xl bg-slate-950/60 border border-slate-800 hover:border-slate-700 transition-colors"
              >
                <button
                  onClick={() => toggleChecklist(item.id, item.done)}
                  className="flex items-center gap-3 text-left flex-1"
                >
                  {done ? (
                    <CheckSquare className="w-5 h-5 text-emerald-400 flex-shrink-0" />
                  ) : (
                    <Square className="w-5 h-5 text-slate-500 flex-shrink-0" />
                  )}
                  <span className={`text-xs sm:text-sm ${done ? 'line-through text-slate-500' : 'text-slate-200'}`}>
                    {item.text}
                  </span>
                </button>
                <CitationPill citation={item.citation} />
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
