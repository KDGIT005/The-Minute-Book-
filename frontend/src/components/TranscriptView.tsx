import type { TranscriptSegment } from '../types/meeting';

interface TranscriptViewProps {
  segments: TranscriptSegment[];
  onTimestampClick: (time: number) => void;
  highlightedSegmentId?: string | null;
}

export default function TranscriptView({
  segments,
  onTimestampClick,
  highlightedSegmentId,
}: TranscriptViewProps) {
  if (segments.length === 0) {
    return (
      <div className="text-center py-16 text-slate font-body">
        <p className="text-lg mb-1">No transcript available</p>
        <p className="text-sm">The transcript will appear here once processing is complete.</p>
      </div>
    );
  }

  return (
    <div className="space-y-1" id="transcript-view">
      {segments.map((seg, i) => {
        const isHighlighted = highlightedSegmentId === seg.id;
        return (
          <div
            key={seg.id}
            id={`segment-${seg.id}`}
            data-start={seg.startTime}
            data-end={seg.endTime}
            className={`flex items-start gap-3 py-2.5 px-3 rounded-lg transition-all duration-500 animate-fade-rise ${
              isHighlighted
                ? 'bg-seal-amber/20 ring-2 ring-seal-amber/70 shadow-xs'
                : 'hover:bg-paper-dark/60'
            }`}
            style={{ animationDelay: `${Math.min(i * 30, 300)}ms` }}
          >
            {/* Timestamp */}
            <button
              onClick={() => onTimestampClick(seg.startTime)}
              className="flex-shrink-0 font-mono text-xs text-slate/70 hover:text-ledger-green
                         transition-colors duration-150 mt-0.5 tabular-nums focus:outline-hidden"
              title={`Jump audio to ${formatTimestamp(seg.startTime)}`}
            >
              {formatTimestamp(seg.startTime)}
            </button>

            {/* Speaker label */}
            <span className="flex-shrink-0 font-mono text-xs font-medium text-ink/50 mt-0.5 w-20 truncate">
              {seg.speakerLabel || 'Speaker'}
            </span>

            {/* Text */}
            <p className="font-body text-sm text-ink leading-relaxed flex-1">
              {seg.text}
            </p>
          </div>
        );
      })}
    </div>
  );
}

function formatTimestamp(seconds: number): string {
  const hrs = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);
  if (hrs > 0) return `${hrs}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}
