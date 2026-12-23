import React, { useState, useRef, useEffect } from 'react';
import {
  Send,
  Bot,
  User,
  Sparkles,
  ExternalLink,
  AlertCircle,
  Clock,
  FileText,
  ChevronDown,
  ChevronUp,
  Trash2,
  Loader2,
} from 'lucide-react';
import { Lecture, ChatMessage, Citation } from '../types';
import { api } from '../services/api';

interface ChatViewProps {
  lecture: Lecture;
  pendingPrompt?: string | null;
  onPendingPromptConsumed?: () => void;
  onCitationClick: (citation: Citation) => void;
}

const buildWelcomeMessage = (title: string): ChatMessage => ({
  id: 'init-welcome',
  role: 'assistant',
  content: `Hello! I'm your **AI Assistant** for **${title}**.\n\nAsk me about concepts, derivations, formulas, or where specific topics were explained. Every answer includes clickable timestamps or slide citations to verify the source.`,
  timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
});

function renderInlineFormatted(text: string): React.ReactNode {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={idx} className="font-semibold text-white">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code
          key={idx}
          className="px-1.5 py-0.5 rounded bg-slate-800/90 text-indigo-300 font-mono text-[12px] border border-slate-700/70"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

export const ChatView: React.FC<ChatViewProps> = ({
  lecture,
  pendingPrompt,
  onPendingPromptConsumed,
  onCitationClick,
}) => {
  const [messages, setMessages] = useState<ChatMessage[]>([buildWelcomeMessage(lecture.title)]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(true);
  const [expandedChunks, setExpandedChunks] = useState<Record<string, boolean>>({});
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  // Load persisted chat history for the active lecture
  useEffect(() => {
    let active = true;
    setLoadingHistory(true);
    api
      .getChatHistory(lecture.id)
      .then((history) => {
        if (!active) return;
        setMessages(history.length > 0 ? history : [buildWelcomeMessage(lecture.title)]);
      })
      .catch(() => {
        if (active) setMessages([buildWelcomeMessage(lecture.title)]);
      })
      .finally(() => {
        if (active) setLoadingHistory(false);
      });
    return () => {
      active = false;
    };
  }, [lecture.id, lecture.title]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const handleSend = async (customQuestion?: string) => {
    const text = (customQuestion ?? input).trim();
    if (!text || loading) return;

    const tempUser: ChatMessage = {
      id: `usr-temp-${Date.now()}`,
      role: 'user',
      content: text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, tempUser]);
    if (!customQuestion) setInput('');
    setLoading(true);

    try {
      const response = await api.askQuestion(lecture.id, text);
      setMessages((prev) => [...prev, response]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: `Could not reach the AI Assistant backend: ${err instanceof Error ? err.message : 'Please try again.'}`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          notEnoughInfo: true,
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  // Auto-send prompt passed from Notes or Source Citation Modal
  useEffect(() => {
    if (pendingPrompt && !loadingHistory) {
      handleSend(pendingPrompt);
      onPendingPromptConsumed?.();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pendingPrompt, loadingHistory]);

  const handleClearChat = async () => {
    try {
      await api.clearChatHistory(lecture.id);
    } catch {
      // Ignore network error, still reset local view
    }
    setMessages([buildWelcomeMessage(lecture.title)]);
    setExpandedChunks({});
  };

  const promptSuggestions =
    lecture.id === 'lec-cs229-backprop'
      ? [
          'Where did the professor explain backpropagation?',
          'Why do Sigmoid activations cause vanishing gradients?',
          'What loss function is used for classification?',
          'What is the capital of France?',
        ]
      : lecture.id === 'lec-cs106b-bst'
      ? [
          'What is the Binary Search Tree invariant?',
          'Why does in-order traversal yield sorted keys?',
          'What happens with sorted input in a BST?',
          'What is the height formula on Slide 3?',
        ]
      : [
          `Summarize the main concepts in ${lecture.title}`,
          'What are the key takeaways to remember for exams?',
          'Which section explains the core principles?',
        ];

  const renderMessageContent = (content: string) => {
    return (
      <div className="space-y-1.5 text-sm leading-relaxed text-slate-200">
        {content.split('\n').map((line, i) => {
          const trimmed = line.trim();
          if (!trimmed) return <div key={i} className="h-1" />;
          if (trimmed.startsWith('### ')) {
            return (
              <h4 key={i} className="text-sm font-bold text-indigo-300 pt-1">
                {trimmed.slice(4)}
              </h4>
            );
          }
          if (trimmed.startsWith('> ')) {
            return (
              <blockquote
                key={i}
                className="border-l-2 border-indigo-500 pl-3 py-1 bg-indigo-500/5 rounded-r-lg text-slate-200 italic"
              >
                {renderInlineFormatted(trimmed.slice(2))}
              </blockquote>
            );
          }
          if (/^[-*]\s+/.test(trimmed)) {
            return (
              <div key={i} className="flex gap-2 pl-1">
                <span className="text-indigo-400">•</span>
                <span>{renderInlineFormatted(trimmed.replace(/^[-*]\s+/, ''))}</span>
              </div>
            );
          }
          if (/^\d+\.\s+/.test(trimmed)) {
            return (
              <div key={i} className="pl-1">
                {renderInlineFormatted(trimmed)}
              </div>
            );
          }
          return <p key={i}>{renderInlineFormatted(trimmed)}</p>;
        })}
      </div>
    );
  };

  return (
    <div className="max-w-4xl mx-auto bg-slate-900/90 border border-slate-800 rounded-2xl shadow-xl overflow-hidden flex flex-col h-[calc(100vh-220px)] min-h-[520px]">
      {/* Header */}
      <div className="px-5 py-3.5 border-b border-slate-800 flex items-center justify-between bg-slate-900/95">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-violet-500 flex items-center justify-center shadow-md shadow-indigo-600/25">
            <Bot className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="text-sm sm:text-base font-bold text-white">AI Assistant</h3>
              <span className="w-2 h-2 rounded-full bg-emerald-400" />
            </div>
            <p className="text-[11px] text-slate-400">
              Grounded answers with verifiable timestamps &amp; slide references
            </p>
          </div>
        </div>

        <button
          onClick={handleClearChat}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium border border-slate-700 transition-colors"
          title="Clear conversation history"
        >
          <Trash2 className="w-3.5 h-3.5" />
          <span className="hidden sm:inline">Clear</span>
        </button>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-5 space-y-5">
        {loadingHistory ? (
          <div className="flex items-center justify-center h-full text-slate-400 text-sm gap-2">
            <Loader2 className="w-4 h-4 animate-spin text-indigo-400" />
            Loading conversation...
          </div>
        ) : (
          messages.map((msg) => {
            const isUser = msg.role === 'user';
            const isExpanded = !!expandedChunks[msg.id];
            return (
              <div
                key={msg.id}
                className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}
              >
                {!isUser && (
                  <div className="w-8 h-8 rounded-xl bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center text-indigo-400 flex-shrink-0 mt-0.5">
                    <Bot className="w-4 h-4" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] sm:max-w-[78%] rounded-2xl px-4 py-3 border ${
                    isUser
                      ? 'bg-indigo-600 text-white border-indigo-500 shadow-md shadow-indigo-600/20'
                      : msg.notEnoughInfo
                      ? 'bg-amber-950/30 border-amber-500/30'
                      : 'bg-slate-800/70 border-slate-700/80'
                  }`}
                >
                  {msg.notEnoughInfo && (
                    <div className="flex items-center gap-1.5 text-amber-300 text-xs font-semibold mb-1.5">
                      <AlertCircle className="w-3.5 h-3.5" />
                      Insufficient lecture evidence
                    </div>
                  )}

                  {isUser ? (
                    <p className="text-sm leading-relaxed">{msg.content}</p>
                  ) : (
                    renderMessageContent(msg.content)
                  )}

                  {/* Clickable Citation Chips */}
                  {!isUser && msg.citations && msg.citations.length > 0 && (
                    <div className="mt-3 pt-2.5 border-t border-slate-700/60 flex flex-wrap items-center gap-2">
                      <span className="text-[10px] font-mono uppercase tracking-wider text-slate-400">
                        Sources:
                      </span>
                      {msg.citations.map((cit, idx) => (
                        <button
                          key={idx}
                          onClick={() => onCitationClick(cit)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-indigo-500/15 hover:bg-indigo-500/30 text-indigo-300 border border-indigo-500/30 text-xs font-mono font-semibold transition-colors"
                        >
                          {cit.type === 'page' ? (
                            <FileText className="w-3 h-3" />
                          ) : (
                            <Clock className="w-3 h-3" />
                          )}
                          <span>{cit.label}</span>
                          <ExternalLink className="w-2.5 h-2.5 opacity-70" />
                        </button>
                      ))}
                    </div>
                  )}

                  {/* Retrieved passages accordion */}
                  {!isUser && msg.retrievedChunks && msg.retrievedChunks.length > 0 && (
                    <div className="mt-2">
                      <button
                        onClick={() =>
                          setExpandedChunks((prev) => ({ ...prev, [msg.id]: !prev[msg.id] }))
                        }
                        className="inline-flex items-center gap-1 text-[11px] font-mono text-slate-400 hover:text-indigo-300 transition-colors"
                      >
                        <Sparkles className="w-3 h-3" />
                        {msg.retrievedChunks.length} matched passages
                        {isExpanded ? (
                          <ChevronUp className="w-3 h-3" />
                        ) : (
                          <ChevronDown className="w-3 h-3" />
                        )}
                      </button>
                      {isExpanded && (
                        <div className="mt-2 space-y-1.5">
                          {msg.retrievedChunks.map((rc, idx) => (
                            <div
                              key={idx}
                              className="p-2.5 rounded-xl bg-slate-950/70 border border-slate-800 text-[11px] text-slate-300"
                            >
                              <div className="flex justify-between font-mono text-indigo-300 mb-1">
                                <span>
                                  {rc.chunk.locationType === 'page'
                                    ? `Slide ${rc.chunk.pageNumber}`
                                    : `${Math.floor((rc.chunk.startTime || 0) / 60)
                                        .toString()
                                        .padStart(2, '0')}:${Math.floor((rc.chunk.startTime || 0) % 60)
                                        .toString()
                                        .padStart(2, '0')}`}
                                </span>
                                <span className="text-emerald-400">
                                  {Math.round(rc.score * 100)}% match
                                </span>
                              </div>
                              <p className="line-clamp-3 text-slate-400">{rc.chunk.text}</p>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  <div
                    className={`mt-1.5 text-[10px] font-mono ${
                      isUser ? 'text-indigo-100/80 text-right' : 'text-slate-500'
                    }`}
                  >
                    {msg.timestamp}
                  </div>
                </div>

                {isUser && (
                  <div className="w-8 h-8 rounded-xl bg-slate-800 border border-slate-700 flex items-center justify-center text-slate-300 flex-shrink-0 mt-0.5">
                    <User className="w-4 h-4" />
                  </div>
                )}
              </div>
            );
          })
        )}

        {loading && (
          <div className="flex gap-3 items-center">
            <div className="w-8 h-8 rounded-xl bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center text-indigo-400">
              <Bot className="w-4 h-4" />
            </div>
            <div className="px-4 py-3 rounded-2xl bg-slate-800/70 border border-slate-700/80 flex items-center gap-2 text-xs text-slate-300">
              <Loader2 className="w-4 h-4 animate-spin text-indigo-400" />
              Searching lecture index &amp; citing sources...
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Suggestion Chips */}
      <div className="px-5 py-2 border-t border-slate-800/80 bg-slate-900/70 flex gap-2 overflow-x-auto">
        {promptSuggestions.map((prompt) => (
          <button
            key={prompt}
            onClick={() => handleSend(prompt)}
            disabled={loading}
            className="text-[11px] whitespace-nowrap px-3 py-1.5 rounded-full bg-slate-800/90 hover:bg-indigo-600/20 text-slate-300 hover:text-indigo-300 border border-slate-700/80 hover:border-indigo-500/40 transition-all disabled:opacity-50"
          >
            {prompt}
          </button>
        ))}
      </div>

      {/* Input */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="p-4 border-t border-slate-800 bg-slate-950/60 flex items-center gap-2.5"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={`Ask anything about "${lecture.title}"...`}
          className="flex-1 bg-slate-900 border border-slate-700/80 rounded-xl px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/40 focus:border-indigo-500"
        />
        <button
          type="submit"
          disabled={!input.trim() || loading}
          className="inline-flex items-center justify-center w-10 h-10 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-white shadow-md shadow-indigo-600/25 transition-all"
          aria-label="Send message"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );
};
