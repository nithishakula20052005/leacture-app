import React, { useState, useEffect, useCallback } from 'react';
import {
  BookOpen,
  Presentation,
  HelpCircle,
  MessageSquare,
  Tv,
  Loader2,
  AlertCircle,
  RefreshCw,
} from 'lucide-react';
import { Lecture, Citation, UserProgress } from './types';
import { api } from './services/api';
import { Navbar } from './components/Navbar';
import { UploadModal } from './components/UploadModal';
import { NotesView } from './components/NotesView';
import { PresentationView } from './components/PresentationView';
import { QuizView } from './components/QuizView';
import { ChatView } from './components/ChatView';
import { RelatedVideosView } from './components/RelatedVideosView';
import { SourceCitationModal } from './components/SourceCitationModal';

const EMPTY_PROGRESS: UserProgress = {
  understoodTopics: {},
  marginNotes: {},
  checklistState: {},
  miniQuizAnswers: {},
  quizAnswers: {},
  quizCompleted: false,
  quizScore: null,
};

type TabId = 'notes' | 'ppt' | 'chat' | 'quiz' | 'videos';

export function App() {
  const [lectures, setLectures] = useState<Lecture[]>([]);
  const [activeLecture, setActiveLecture] = useState<Lecture | null>(null);
  const [activeTab, setActiveTab] = useState<TabId>('notes');
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null);
  const [pendingPrompt, setPendingPrompt] = useState<string | null>(null);

  const [progress, setProgress] = useState<UserProgress>(EMPTY_PROGRESS);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [backendHealthy, setBackendHealthy] = useState(false);
  const [aiMode, setAiMode] = useState<string>('local-extractive');
  const [toast, setToast] = useState<string | null>(null);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 2800);
  };

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [health, list] = await Promise.all([api.getHealth(), api.getLectures()]);
      setBackendHealthy(health.status === 'healthy');
      setAiMode(health.aiMode);
      setLectures(list);
      setActiveLecture((prev) => {
        if (prev && list.some((l) => l.id === prev.id)) {
          return list.find((l) => l.id === prev.id) || list[0] || null;
        }
        return list[0] || null;
      });
    } catch (err) {
      setBackendHealthy(false);
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to connect to the LearnEasy backend API. Make sure the server is running.',
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  // Load persisted progress when active lecture changes
  useEffect(() => {
    if (!activeLecture) return;
    let mounted = true;
    api
      .getProgress(activeLecture.id)
      .then((p) => {
        if (mounted) setProgress(p);
      })
      .catch(() => {
        if (mounted) setProgress(EMPTY_PROGRESS);
      });
    return () => {
      mounted = false;
    };
  }, [activeLecture?.id]);

  const handleSaveProgress = (next: UserProgress) => {
    setProgress(next);
    if (!activeLecture) return;
    api.saveProgress(activeLecture.id, next).catch(() => {
      // Non-fatal; local UI stays responsive
    });
  };

  const handleAskAI = (promptText: string) => {
    setPendingPrompt(promptText);
    setActiveTab('chat');
  };

  const handleDeleteLecture = async (lecture: Lecture) => {
    try {
      await api.deleteLecture(lecture.id);
      const remaining = lectures.filter((l) => l.id !== lecture.id);
      setLectures(remaining);
      setActiveLecture(remaining[0] || null);
      showToast(`Deleted "${lecture.title}"`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed');
    }
  };

  const handleLectureUpdated = (updated: Lecture) => {
    setLectures((prev) => prev.map((l) => (l.id === updated.id ? updated : l)));
    setActiveLecture(updated);
  };

  const tabs: { id: TabId; label: string; icon: React.FC<{ className?: string }> }[] = [
    { id: 'notes', label: 'Interactive Notes', icon: BookOpen },
    { id: 'ppt', label: 'Lecture PPT', icon: Presentation },
    { id: 'chat', label: 'AI Assistant', icon: MessageSquare },
    { id: 'quiz', label: 'Quiz & Review', icon: HelpCircle },
    { id: 'videos', label: 'Similar Videos', icon: Tv },
  ];

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col font-sans selection:bg-indigo-500/30 selection:text-indigo-200">
      <Navbar
        lectures={lectures}
        activeLecture={activeLecture}
        backendHealthy={backendHealthy}
        aiMode={aiMode}
        onSelectLecture={(lec) => setActiveLecture(lec)}
        onDeleteLecture={handleDeleteLecture}
        onOpenUpload={() => setIsUploadOpen(true)}
      />

      <main className="flex-1 max-w-6xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-6 space-y-6">
        {loading ? (
          <div className="flex flex-col items-center justify-center py-28 gap-3 text-slate-400">
            <Loader2 className="w-8 h-8 animate-spin text-indigo-400" />
            <p className="text-sm font-medium">Loading LearnEasy workspace...</p>
          </div>
        ) : error ? (
          <div className="max-w-lg mx-auto bg-slate-900 border border-rose-500/30 rounded-2xl p-6 text-center space-y-4 shadow-xl my-12">
            <AlertCircle className="w-10 h-10 text-rose-400 mx-auto" />
            <div className="space-y-1">
              <h2 className="text-base font-bold text-white">Backend Connection Issue</h2>
              <p className="text-xs text-slate-400">{error}</p>
            </div>
            <button
              onClick={loadWorkspace}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition-colors"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Retry Connection
            </button>
          </div>
        ) : !activeLecture ? (
          <div className="max-w-lg mx-auto bg-slate-900 border border-slate-800 rounded-2xl p-8 text-center space-y-4 my-12">
            <h2 className="text-lg font-bold text-white">No Lectures Yet</h2>
            <p className="text-sm text-slate-400">
              Upload a PDF slide deck, video, audio recording, or paste a lecture link to get started.
            </p>
            <button
              onClick={() => setIsUploadOpen(true)}
              className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold"
            >
              Upload Your First Lecture
            </button>
          </div>
        ) : (
          <>
            {/* Navigation Tabs */}
            <div className="flex items-center justify-between gap-3 overflow-x-auto bg-slate-900/90 p-1.5 rounded-2xl border border-slate-800 shadow-xl backdrop-blur-md">
              <div className="flex items-center gap-1.5">
                {tabs.map((t) => {
                  const Icon = t.icon;
                  const isActive = activeTab === t.id;
                  return (
                    <button
                      key={t.id}
                      onClick={() => setActiveTab(t.id)}
                      className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold transition-all whitespace-nowrap ${
                        isActive
                          ? 'bg-gradient-to-r from-indigo-600 to-indigo-500 text-white shadow-md shadow-indigo-600/30'
                          : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                      }`}
                    >
                      <Icon className="w-4 h-4" />
                      <span>{t.label}</span>
                    </button>
                  );
                })}
              </div>
              <div className="hidden sm:flex items-center gap-2 text-xs font-mono text-slate-400 pr-3">
                <span className="w-2 h-2 rounded-full bg-emerald-400" />
                <span>{activeLecture.courseCode}</span>
              </div>
            </div>

            {/* Tab Views */}
            <div>
              {activeTab === 'notes' && (
                <NotesView
                  lecture={activeLecture}
                  progress={progress}
                  onSaveProgress={handleSaveProgress}
                  onCitationClick={(cit) => setSelectedCitation(cit)}
                  onAskAI={handleAskAI}
                />
              )}

              {activeTab === 'ppt' && (
                <PresentationView
                  lecture={activeLecture}
                  onLectureUpdated={handleLectureUpdated}
                  onCitationClick={(cit) => setSelectedCitation(cit)}
                />
              )}

              {activeTab === 'chat' && (
                <ChatView
                  lecture={activeLecture}
                  pendingPrompt={pendingPrompt}
                  onPendingPromptConsumed={() => setPendingPrompt(null)}
                  onCitationClick={(cit) => setSelectedCitation(cit)}
                />
              )}

              {activeTab === 'quiz' && (
                <QuizView
                  quiz={activeLecture.quiz}
                  lectureTitle={activeLecture.title}
                  progress={progress}
                  onSaveProgress={handleSaveProgress}
                  onCitationClick={(cit) => setSelectedCitation(cit)}
                />
              )}

              {activeTab === 'videos' && <RelatedVideosView lecture={activeLecture} />}
            </div>
          </>
        )}
      </main>

      {/* Modals */}
      {activeLecture && (
        <SourceCitationModal
          citation={selectedCitation}
          lecture={activeLecture}
          onClose={() => setSelectedCitation(null)}
          onAskAI={handleAskAI}
        />
      )}

      <UploadModal
        isOpen={isUploadOpen}
        onClose={() => setIsUploadOpen(false)}
        onUploadComplete={(newLec) => {
          setLectures((prev) => [newLec, ...prev.filter((l) => l.id !== newLec.id)]);
          setActiveLecture(newLec);
          setActiveTab('notes');
          showToast(`"${newLec.title}" processed and ready!`);
        }}
      />

      {toast && (
        <div className="fixed bottom-5 right-5 z-50 px-4 py-2.5 rounded-xl bg-slate-800 border border-emerald-500/40 text-emerald-200 text-xs font-semibold shadow-2xl">
          {toast}
        </div>
      )}
    </div>
  );
}

export default App;
