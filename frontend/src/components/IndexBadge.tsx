import { useState } from 'react';
import type { IndexStatus, MeetingStatus } from '../types/meeting';
import { reindexMeeting } from '../api/meetings';

interface IndexBadgeProps {
  indexStatus?: IndexStatus | null;
  status?: MeetingStatus;
  meetingId: string;
  onReindexSuccess?: () => void;
}

export default function IndexBadge({
  indexStatus,
  status,
  meetingId,
  onReindexSuccess,
}: IndexBadgeProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleRetry = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setLoading(true);
    setError(null);
    try {
      await reindexMeeting(meetingId);
      if (onReindexSuccess) {
        onReindexSuccess();
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Reindexing failed');
    } finally {
      setLoading(false);
    }
  };

  if (status === 'INDEXING') {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-mono font-medium bg-seal-amber/10 text-seal-amber">
        <span className="w-1.5 h-1.5 rounded-full bg-seal-amber animate-pulse" />
        Indexing…
      </span>
    );
  }

  if (indexStatus === 'INDEXED') {
    return (
      <span
        className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-mono font-medium bg-ledger-green/10 text-ledger-green"
        title="Indexed into vector store for RAG search"
      >
        <span className="w-1.5 h-1.5 rounded-full bg-ledger-green" />
        Searchable
      </span>
    );
  }

  // Not indexed or failed
  const isFailed = indexStatus === 'FAILED';

  return (
    <div className="inline-flex items-center gap-2">
      <span
        className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-xs font-mono font-medium ${
          isFailed ? 'bg-red-50 text-red-700' : 'bg-slate/10 text-slate'
        }`}
      >
        <span className={`w-1.5 h-1.5 rounded-full ${isFailed ? 'bg-red-500' : 'bg-slate/60'}`} />
        {isFailed ? 'Not indexed' : 'Unindexed'}
      </span>
      {status === 'DONE' && (
        <button
          onClick={handleRetry}
          disabled={loading}
          className="text-xs font-mono text-ledger-green hover:underline focus:outline-hidden disabled:opacity-50"
          title="Index this meeting into vector memory"
        >
          {loading ? 'Queueing…' : 'Retry'}
        </button>
      )}
      {error && <span className="text-[10px] text-red-500">{error}</span>}
    </div>
  );
}
