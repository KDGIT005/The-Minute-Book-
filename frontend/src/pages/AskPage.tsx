import { useState, useEffect, useRef } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { searchMeetings, listMeetings } from '../api/meetings';
import type { MeetingListItem, SearchCitation, SearchResponse } from '../types/meeting';

interface HistoryItem {
  id: string;
  question: string;
  response: SearchResponse;
  timestamp: Date;
}

const STARTER_PROMPTS = [
  'What deadlines were mentioned?',
  'What did we decide about the roadmap?',
  'Who was assigned to the action items?',
  'What key blockers or risks were discussed?',
];

export default function AskPage() {
  const [searchParams] = useSearchParams();
  const preselectedMeetingId = searchParams.get('meetingId');

  const [question, setQuestion] = useState('');
  const [meetings, setMeetings] = useState<MeetingListItem[]>([]);
  const [scope, setScope] = useState<'all' | 'single' | 'dates'>('all');
  const [selectedMeetingId, setSelectedMeetingId] = useState<string>('');
  const [dateFrom, setDateFrom] = useState('');
  const [dateTo, setDateTo] = useState('');

  const [loading, setLoading] = useState(false);
  const [isWakingUp, setIsWakingUp] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [currentResult, setCurrentResult] = useState<SearchResponse | null>(null);
  const [history, setHistory] = useState<HistoryItem[]>([]);

  const inputRef = useRef<HTMLInputElement>(null);

  // Load meeting list for scoping
  useEffect(() => {
    listMeetings()
      .then((data) => {
        const doneMeetings = data.filter((m) => m.status === 'DONE');
        setMeetings(doneMeetings);

        if (preselectedMeetingId && doneMeetings.some((m) => m.id === preselectedMeetingId)) {
          setScope('single');
          setSelectedMeetingId(preselectedMeetingId);
        }
      })
      .catch(() => {});
  }, [preselectedMeetingId]);

  // Show "Waking up AI service" message if search takes longer than 3.5s
  useEffect(() => {
    let timer: NodeJS.Timeout;
    if (loading) {
      timer = setTimeout(() => {
        setIsWakingUp(true);
      }, 3500);
    } else {
      setIsWakingUp(false);
    }
    return () => clearTimeout(timer);
  }, [loading]);

  const handleSearch = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const q = question.trim();
    if (!q || q.length < 3 || loading) return;

    setLoading(true);
    setError(null);

    const payloadMeetingIds =
      scope === 'single' && selectedMeetingId ? [selectedMeetingId] : undefined;
    const payloadDateFrom = scope === 'dates' && dateFrom ? dateFrom : undefined;
    const payloadDateTo = scope === 'dates' && dateTo ? dateTo : undefined;

    try {
      const resp = await searchMeetings({
        question: q,
        meetingIds: payloadMeetingIds,
        dateFrom: payloadDateFrom,
        dateTo: payloadDateTo,
        topK: 5,
      });

      setCurrentResult(resp);

      // Append to in-session history
      const historyEntry: HistoryItem = {
        id: Math.random().toString(36).substring(2, 9),
        question: q,
        response: resp,
        timestamp: new Date(),
      };
      setHistory((prev) => [historyEntry, ...prev]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to query the AI assistant. Please try again.'
      );
    } finally {
      setLoading(false);
    }
  };

  const handleStarterClick = (prompt: string) => {
    setQuestion(prompt);
    inputRef.current?.focus();
  };

  const formatTimestamp = (seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  // Helper to render answer text with clickable [n] citations
  const renderFormattedAnswer = (answer: string, citations: SearchCitation[]) => {
    const parts = answer.split(/(\[\d+\])/g);
    return parts.map((part, index) => {
      const match = part.match(/\[(\d+)\]/);
      if (match) {
        const citationNum = parseInt(match[1], 10);
        const citation = citations.find((c) => c.index === citationNum);
        if (citation) {
          return (
            <Link
              key={index}
              to={`/app/meetings/${citation.meetingId}?t=${citation.startSeconds}`}
              className="inline-flex items-center justify-center mx-0.5 px-1.5 py-0.5 text-xs font-mono font-semibold
                         bg-ledger-green/10 text-ledger-green hover:bg-ledger-green hover:text-paper
                         rounded transition-all duration-150 no-underline align-baseline"
              title={`View in "${citation.meetingTitle}" at ${formatTimestamp(citation.startSeconds)}`}
            >
              [{citationNum}]
            </Link>
          );
        }
      }
      return <span key={index}>{part}</span>;
    });
  };

  return (
    <div className="max-w-4xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center gap-2 text-xs font-mono font-semibold uppercase tracking-wider text-ledger-green mb-2">
          <span className="w-2 h-2 rounded-full bg-ledger-green" />
          RAG Synthesis
        </div>
        <h1 className="font-display text-3xl sm:text-4xl font-bold text-ink tracking-tight mb-2">
          Ask Your Meetings
        </h1>
        <p className="font-body text-slate text-base">
          Query your collective transcript history. Every answer is grounded with clickable timestamped receipts.
        </p>
      </div>

      {/* Query Bar */}
      <form onSubmit={handleSearch} className="mb-6">
        <div className="relative flex items-center border-2 border-hairline rounded-2xl bg-paper shadow-sm hover:border-ink/30 focus-within:border-ledger-green transition-all duration-200">
          <div className="pl-4 pr-2 text-slate">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="11" cy="11" r="8"></circle>
              <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
            </svg>
          </div>
          <input
            ref={inputRef}
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            disabled={loading}
            placeholder="What decisions were made regarding the API launch?"
            aria-label="Ask a question about your meetings"
            className="w-full py-4 px-2 bg-transparent font-body text-base text-ink placeholder:text-slate/60 focus:outline-hidden"
          />
          <div className="pr-3">
            <button
              type="submit"
              disabled={loading || question.trim().length < 3}
              className="px-5 py-2.5 rounded-xl bg-ink text-paper font-body text-sm font-semibold
                         hover:bg-ink/90 disabled:opacity-40 disabled:cursor-not-allowed
                         transition-all duration-150 shadow-xs flex items-center gap-2"
            >
              {loading ? (
                <>
                  <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
                    <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" fill="none" strokeDasharray="31.4 31.4" strokeLinecap="round" />
                  </svg>
                  <span>Searching…</span>
                </>
              ) : (
                <span>Ask</span>
              )}
            </button>
          </div>
        </div>

        {/* Scope Controls */}
        <div className="flex flex-wrap items-center gap-3 mt-3 text-xs font-body text-slate">
          <span className="font-semibold text-ink/70">Scope:</span>
          <div className="inline-flex rounded-lg border border-hairline p-0.5 bg-paper-dark/30">
            <button
              type="button"
              onClick={() => setScope('all')}
              className={`px-3 py-1 rounded-md transition-colors ${
                scope === 'all'
                  ? 'bg-paper text-ink font-semibold shadow-2xs'
                  : 'text-slate hover:text-ink'
              }`}
            >
              All meetings
            </button>
            <button
              type="button"
              onClick={() => setScope('single')}
              className={`px-3 py-1 rounded-md transition-colors ${
                scope === 'single'
                  ? 'bg-paper text-ink font-semibold shadow-2xs'
                  : 'text-slate hover:text-ink'
              }`}
            >
              Specific meeting
            </button>
            <button
              type="button"
              onClick={() => setScope('dates')}
              className={`px-3 py-1 rounded-md transition-colors ${
                scope === 'dates'
                  ? 'bg-paper text-ink font-semibold shadow-2xs'
                  : 'text-slate hover:text-ink'
              }`}
            >
              Date range
            </button>
          </div>

          {scope === 'single' && (
            <select
              value={selectedMeetingId}
              onChange={(e) => setSelectedMeetingId(e.target.value)}
              className="px-2.5 py-1 rounded-lg border border-hairline bg-paper text-ink text-xs focus:outline-hidden"
            >
              <option value="">Choose meeting…</option>
              {meetings.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.title}
                </option>
              ))}
            </select>
          )}

          {scope === 'dates' && (
            <div className="flex items-center gap-1.5">
              <input
                type="date"
                value={dateFrom}
                onChange={(e) => setDateFrom(e.target.value)}
                className="px-2 py-1 rounded-lg border border-hairline bg-paper text-ink text-xs"
              />
              <span>to</span>
              <input
                type="date"
                value={dateTo}
                onChange={(e) => setDateTo(e.target.value)}
                className="px-2 py-1 rounded-lg border border-hairline bg-paper text-ink text-xs"
              />
            </div>
          )}
        </div>

        {/* Starter Chips */}
        <div className="flex flex-wrap items-center gap-2 mt-4">
          <span className="text-xs text-slate font-body">Try:</span>
          {STARTER_PROMPTS.map((prompt, i) => (
            <button
              key={i}
              type="button"
              onClick={() => handleStarterClick(prompt)}
              className="text-xs font-body px-3 py-1 rounded-full border border-hairline bg-paper-dark/40
                         hover:bg-paper-dark text-slate hover:text-ink transition-colors duration-150"
            >
              {prompt}
            </button>
          ))}
        </div>
      </form>

      {/* Loading state */}
      {loading && (
        <div className="p-8 rounded-2xl border border-hairline bg-paper/70 shadow-xs mb-8 animate-pulse">
          <div className="flex items-center gap-3 text-ledger-green mb-4">
            <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
              <circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="3" fill="none" strokeDasharray="31.4 31.4" strokeLinecap="round" />
            </svg>
            <span className="font-body text-sm font-semibold">Searching your ledger…</span>
          </div>
          <div className="space-y-3">
            <div className="h-4 bg-hairline/60 rounded w-3/4" />
            <div className="h-4 bg-hairline/60 rounded w-5/6" />
            <div className="h-4 bg-hairline/60 rounded w-2/3" />
          </div>

          {isWakingUp && (
            <div className="mt-4 p-3 rounded-lg bg-seal-amber/10 border border-seal-amber/20 text-seal-amber text-xs font-body animate-fade-rise">
              Waking up the AI service — this can take a few seconds on cold starts.
            </div>
          )}
        </div>
      )}

      {/* Error state */}
      {error && !loading && (
        <div className="p-6 rounded-2xl border border-red-200 bg-red-50 mb-8">
          <p className="font-body text-sm text-red-700 mb-3">{error}</p>
          <button
            onClick={() => handleSearch()}
            className="px-4 py-1.5 rounded-lg bg-red-700 text-white font-body text-xs font-semibold hover:bg-red-800 transition-colors"
          >
            Retry
          </button>
        </div>
      )}

      {/* Answer Region */}
      {currentResult && !loading && (
        <section
          aria-live="polite"
          className="p-8 rounded-2xl border border-hairline bg-paper shadow-sm mb-10 animate-fade-rise"
        >
          {currentResult.found ? (
            <>
              <div className="flex items-center justify-between border-b border-hairline pb-4 mb-5">
                <span className="text-xs font-mono font-semibold uppercase tracking-wider text-ledger-green flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-ledger-green" />
                  Grounded Synthesis
                </span>
                <span className="text-xs font-mono text-slate">
                  {currentResult.citations.length} cited {currentResult.citations.length === 1 ? 'excerpt' : 'excerpts'}
                </span>
              </div>

              {/* Answer Content */}
              <div className="font-body text-ink text-base sm:text-lg leading-relaxed mb-8">
                {renderFormattedAnswer(currentResult.answer, currentResult.citations)}
              </div>

              {/* Sources List */}
              {currentResult.citations.length > 0 && (
                <div className="border-t border-hairline pt-6">
                  <h3 className="font-display text-sm font-bold text-ink uppercase tracking-wider mb-4">
                    Sources & Receipts
                  </h3>
                  <div className="space-y-3">
                    {currentResult.citations.map((c) => (
                      <div
                        key={c.index}
                        className="p-4 rounded-xl border border-hairline/80 bg-paper-dark/30 hover:bg-paper-dark/60 transition-colors"
                      >
                        <div className="flex items-center justify-between gap-3 mb-2">
                          <div className="flex items-center gap-2">
                            <span className="inline-flex items-center justify-center w-5 h-5 rounded-full bg-ledger-green text-paper font-mono text-xs font-bold">
                              {c.index}
                            </span>
                            <span className="font-display font-semibold text-sm text-ink">
                              {c.meetingTitle}
                            </span>
                            <span className="text-xs font-body text-slate">({c.meetingDate})</span>
                          </div>
                          <Link
                            to={`/app/meetings/${c.meetingId}?t=${c.startSeconds}`}
                            className="inline-flex items-center gap-1 text-xs font-mono text-ledger-green hover:underline"
                          >
                            <span>{formatTimestamp(c.startSeconds)}</span>
                            <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                              <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path>
                              <polyline points="15 3 21 3 21 9"></polyline>
                              <line x1="10" y1="14" x2="21" y2="3"></line>
                            </svg>
                          </Link>
                        </div>
                        <p className="font-body text-xs text-ink/80 leading-relaxed line-clamp-2 italic">
                          "{c.snippet}"
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="text-center py-6">
              <div className="w-12 h-12 rounded-full bg-slate/10 text-slate flex items-center justify-center mx-auto mb-3">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <circle cx="12" cy="12" r="10"></circle>
                  <line x1="12" y1="8" x2="12" y2="12"></line>
                  <line x1="12" y1="16" x2="12.01" y2="16"></line>
                </svg>
              </div>
              <h3 className="font-display text-lg font-bold text-ink mb-1">
                Not found in meetings
              </h3>
              <p className="font-body text-sm text-slate max-w-md mx-auto">
                {currentResult.answer ||
                  'Nothing in your indexed meetings answers this. Try rephrasing or widening your scope.'}
              </p>
            </div>
          )}
        </section>
      )}

      {/* Zero meetings prompt */}
      {meetings.length === 0 && !loading && (
        <div className="p-8 rounded-2xl border border-hairline bg-paper text-center">
          <h3 className="font-display text-lg font-bold text-ink mb-2">No processed meetings yet</h3>
          <p className="font-body text-sm text-slate mb-4">
            Upload your first meeting recording to unlock semantic question-answering across your transcript history.
          </p>
          <Link
            to="/app/upload"
            className="inline-flex px-4 py-2 rounded-xl bg-ink text-paper font-body text-sm font-semibold hover:bg-ink/90 transition-colors no-underline"
          >
            Upload audio
          </Link>
        </div>
      )}

      {/* Session History */}
      {history.length > 1 && (
        <div className="border-t border-hairline pt-8">
          <h2 className="font-display text-lg font-bold text-ink mb-4">
            Previous questions in this session
          </h2>
          <div className="space-y-3">
            {history.slice(1).map((item) => (
              <button
                key={item.id}
                onClick={() => {
                  setQuestion(item.question);
                  setCurrentResult(item.response);
                }}
                className="w-full text-left p-4 rounded-xl border border-hairline bg-paper hover:bg-paper-dark/50 transition-colors"
              >
                <div className="flex items-center justify-between text-xs text-slate font-mono mb-1">
                  <span className="font-medium text-ink truncate max-w-md">{item.question}</span>
                  <span>{item.response.found ? 'Found' : 'Not found'}</span>
                </div>
                <p className="font-body text-xs text-slate truncate">{item.response.answer}</p>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
