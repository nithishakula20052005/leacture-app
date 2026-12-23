import React, { useEffect, useState } from 'react';
import {
  CheckCircle2,
  XCircle,
  ExternalLink,
  RotateCcw,
  Award,
  Clock,
  FileText,
} from 'lucide-react';
import confetti from 'canvas-confetti';
import { QuizQuestion, Citation, UserProgress } from '../types';

interface QuizViewProps {
  quiz: QuizQuestion[];
  lectureTitle: string;
  progress: UserProgress;
  onSaveProgress: (next: UserProgress) => void;
  onCitationClick: (citation: Citation) => void;
}

export const QuizView: React.FC<QuizViewProps> = ({
  quiz,
  lectureTitle,
  progress,
  onSaveProgress,
  onCitationClick,
}) => {
  const [userAnswers, setUserAnswers] = useState<Record<string, number>>(progress.quizAnswers || {});
  const [showResults, setShowResults] = useState<boolean>(!!progress.quizCompleted);

  useEffect(() => {
    setUserAnswers(progress.quizAnswers || {});
    setShowResults(!!progress.quizCompleted);
  }, [lectureTitle, progress.quizAnswers, progress.quizCompleted]);

  if (quiz.length === 0) {
    return (
      <div className="max-w-3xl mx-auto bg-slate-900/90 border border-slate-800 rounded-2xl p-10 text-center text-slate-400">
        No quiz questions available for this lecture yet.
      </div>
    );
  }

  const handleSelectOption = (questionId: string, optionIdx: number) => {
    if (userAnswers[questionId] !== undefined) return;
    const nextAnswers = { ...userAnswers, [questionId]: optionIdx };
    setUserAnswers(nextAnswers);

    const isComplete = Object.keys(nextAnswers).length === quiz.length;
    const computedScore = quiz.filter((q) => nextAnswers[q.id] === q.correctAnswer).length;

    onSaveProgress({
      ...progress,
      quizAnswers: nextAnswers,
      quizCompleted: isComplete,
      quizScore: isComplete ? computedScore : null,
    });

    if (isComplete) {
      setTimeout(() => {
        setShowResults(true);
        if (computedScore / quiz.length >= 0.75) {
          confetti({ particleCount: 90, spread: 65, origin: { y: 0.6 } });
        }
      }, 350);
    }
  };

  const handleReset = () => {
    setUserAnswers({});
    setShowResults(false);
    onSaveProgress({
      ...progress,
      quizAnswers: {},
      quizCompleted: false,
      quizScore: null,
    });
  };

  const score = quiz.filter((q) => userAnswers[q.id] === q.correctAnswer).length;
  const percentage = Math.round((score / quiz.length) * 100);

  return (
    <div className="space-y-6 max-w-3xl mx-auto">
      {/* Header */}
      <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-6 shadow-xl flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider bg-indigo-500/15 text-indigo-400 border border-indigo-500/30">
              Quiz &amp; Review
            </span>
            <span className="text-xs text-slate-400 font-mono">
              {Object.keys(userAnswers).length} / {quiz.length} Answered
            </span>
          </div>
          <h3 className="text-base sm:text-lg font-bold text-white">{lectureTitle}</h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Every question cites its exact timestamp or slide reference. Progress saves automatically.
          </p>
        </div>
        {Object.keys(userAnswers).length > 0 && (
          <button
            onClick={handleReset}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-colors"
          >
            <RotateCcw className="w-3.5 h-3.5 text-indigo-400" />
            Retake Quiz
          </button>
        )}
      </div>

      {/* Results Banner */}
      {showResults && (
        <div className="bg-gradient-to-r from-indigo-900/60 via-slate-900 to-emerald-950/40 border border-indigo-500/40 rounded-2xl p-6 shadow-2xl flex items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="w-14 h-14 rounded-2xl bg-indigo-600/30 border border-indigo-500/40 flex items-center justify-center">
              <Award className="w-7 h-7 text-indigo-300" />
            </div>
            <div>
              <p className="text-xs uppercase font-mono tracking-wider text-indigo-300">
                Quiz Completed
              </p>
              <h4 className="text-2xl font-extrabold text-white">
                {score} / {quiz.length} ({percentage}%)
              </h4>
              <p className="text-xs text-slate-300 mt-0.5">
                {percentage >= 75
                  ? 'Strong mastery! Try asking the AI Assistant a deeper follow-up.'
                  : 'Click the citation badges below to review the explanations.'}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Questions */}
      <div className="space-y-4">
        {quiz.map((q, qIdx) => {
          const picked = userAnswers[q.id];
          const answered = picked !== undefined;
          const isCorrect = picked === q.correctAnswer;

          return (
            <div
              key={q.id}
              className="bg-slate-900/90 border border-slate-800 rounded-2xl p-5 sm:p-6 space-y-4 shadow-lg"
            >
              <div className="flex items-start justify-between gap-3">
                <h4 className="text-sm sm:text-base font-semibold text-white leading-snug">
                  <span className="text-indigo-400 font-mono mr-2">Q{qIdx + 1}.</span>
                  {q.question}
                </h4>
                <button
                  onClick={() => onCitationClick(q.citation)}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-indigo-500/20 text-indigo-300 border border-slate-700 hover:border-indigo-500/40 text-[11px] font-mono flex-shrink-0 transition-colors"
                >
                  {q.citation.type === 'page' ? (
                    <FileText className="w-3 h-3" />
                  ) : (
                    <Clock className="w-3 h-3" />
                  )}
                  {q.citation.label}
                  <ExternalLink className="w-2.5 h-2.5 opacity-70" />
                </button>
              </div>

              <div className="space-y-2">
                {q.options.map((opt, optIdx) => {
                  const isPicked = picked === optIdx;
                  const isRightOpt = q.correctAnswer === optIdx;
                  let styles =
                    'bg-slate-800/60 border-slate-700/80 text-slate-200 hover:bg-slate-800 hover:border-indigo-500/40';
                  if (answered) {
                    if (isRightOpt) {
                      styles = 'bg-emerald-500/15 border-emerald-500/50 text-emerald-200';
                    } else if (isPicked && !isRightOpt) {
                      styles = 'bg-rose-500/15 border-rose-500/50 text-rose-200';
                    } else {
                      styles = 'bg-slate-900/40 border-slate-800 text-slate-500';
                    }
                  }

                  return (
                    <button
                      key={optIdx}
                      onClick={() => handleSelectOption(q.id, optIdx)}
                      disabled={answered}
                      className={`w-full text-left px-4 py-3 rounded-xl border text-xs sm:text-sm font-medium transition-all flex items-center justify-between gap-3 ${styles}`}
                    >
                      <span>{opt}</span>
                      {answered && isRightOpt && (
                        <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                      )}
                      {answered && isPicked && !isRightOpt && (
                        <XCircle className="w-4 h-4 text-rose-400 flex-shrink-0" />
                      )}
                    </button>
                  );
                })}
              </div>

              {answered && (
                <div
                  className={`p-3.5 rounded-xl border text-xs leading-relaxed ${
                    isCorrect
                      ? 'bg-emerald-500/10 border-emerald-500/25 text-emerald-200'
                      : 'bg-indigo-500/10 border-indigo-500/25 text-indigo-100'
                  }`}
                >
                  <strong className="font-semibold">
                    {isCorrect ? 'Correct! ' : 'Explanation: '}
                  </strong>
                  {q.explanation}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
