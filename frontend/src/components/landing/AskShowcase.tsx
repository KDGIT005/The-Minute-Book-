import { useState, useEffect } from 'react';
import { Badge } from '@/components/ui/badge';
import { Link } from 'react-router-dom';

const SAMPLE_QUESTION = 'What was the agreed date for the mobile beta launch?';

export default function AskShowcase() {
  const [displayedText, setDisplayedText] = useState('');
  const [isTypingComplete, setIsTypingComplete] = useState(false);

  useEffect(() => {
    // Check if user prefers reduced motion
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReducedMotion) {
      setDisplayedText(SAMPLE_QUESTION);
      setIsTypingComplete(true);
      return;
    }

    let currentIndex = 0;
    const interval = setInterval(() => {
      if (currentIndex < SAMPLE_QUESTION.length) {
        setDisplayedText(SAMPLE_QUESTION.slice(0, currentIndex + 1));
        currentIndex++;
      } else {
        setIsTypingComplete(true);
        clearInterval(interval);
      }
    }, 40);

    return () => clearInterval(interval);
  }, []);

  return (
    <section className="py-24 sm:py-32 border-t border-hairline/60 bg-paper-dark/20 scroll-mt-12">
      <div className="max-w-6xl mx-auto px-6">
        
        {/* Section Header */}
        <div className="max-w-2xl mb-12 sm:mb-16 space-y-4">
          <Badge
            variant="outline"
            className="text-xs uppercase tracking-widest font-mono py-1 px-3 border-hairline bg-paper-dark text-ledger-green font-semibold"
          >
            Ask Your Meetings
          </Badge>
          <h2 className="font-display text-3xl sm:text-5xl font-medium tracking-tight text-ink">
            Answers with receipts.
          </h2>
          <p className="font-body text-slate text-base sm:text-lg leading-relaxed">
            Never comb through hours of recordings again. Ask across every meeting you've ever held and receive grounded answers with verifiable timestamps.
          </p>
        </div>

        {/* Demo Frame */}
        <div className="max-w-3xl mx-auto rounded-2xl border-2 border-hairline bg-paper shadow-md p-6 sm:p-8 space-y-6">
          
          {/* Example Label */}
          <div className="flex items-center justify-between border-b border-hairline pb-3 text-xs font-mono text-slate">
            <span className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-ledger-green animate-pulse" />
              Interactive Example
            </span>
            <span className="text-[11px] uppercase tracking-wider text-slate/80">No API call · Mock data</span>
          </div>

          {/* Question Input Visual */}
          <div className="flex items-center gap-3 p-3.5 rounded-xl border border-hairline bg-paper-dark/30">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-slate flex-shrink-0">
              <circle cx="11" cy="11" r="8"></circle>
              <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
            </svg>
            <div className="font-body text-sm sm:text-base text-ink font-medium min-h-[24px]">
              {displayedText}
              {!isTypingComplete && <span className="inline-block w-1.5 h-4 ml-0.5 bg-ink animate-pulse align-middle" />}
            </div>
          </div>

          {/* Answer Card */}
          <div className="rounded-xl border border-ledger-green/20 bg-ledger-green/5 p-5 sm:p-6 space-y-4">
            <div className="flex items-center justify-between text-xs font-mono text-ledger-green">
              <span className="font-semibold uppercase tracking-wider">Grounded Synthesis</span>
              <span>2 sources cited</span>
            </div>

            <p className="font-body text-base sm:text-lg text-ink leading-relaxed">
              The mobile beta launch was confirmed for <strong>July 15th</strong>{' '}
              <span className="inline-flex items-center justify-center px-1.5 py-0.5 text-xs font-mono font-bold bg-ledger-green text-paper rounded">
                [1]
              </span>{' '}
              during the engineering sprint sync, moving back from the initial June target{' '}
              <span className="inline-flex items-center justify-center px-1.5 py-0.5 text-xs font-mono font-bold bg-ledger-green text-paper rounded">
                [2]
              </span>{' '}
              to accommodate the database migration.
            </p>

            {/* Sources Excerpts */}
            <div className="border-t border-ledger-green/15 pt-4 space-y-2.5">
              <div className="text-xs font-mono font-semibold text-ink/70 uppercase tracking-wider">
                Verifiable Excerpts
              </div>

              <div className="p-3 rounded-lg border border-hairline bg-paper text-xs space-y-1">
                <div className="flex items-center justify-between font-mono text-slate">
                  <span className="font-semibold text-ink">[1] Engineering Sprint Sync</span>
                  <span className="text-ledger-green font-semibold">12 Mar · 14:32</span>
                </div>
                <p className="font-body text-ink/80 italic">
                  "Let's lock in July 15th for the mobile beta release. That gives the QA team two full weeks to test the new auth endpoints."
                </p>
              </div>

              <div className="p-3 rounded-lg border border-hairline bg-paper text-xs space-y-1">
                <div className="flex items-center justify-between font-mono text-slate">
                  <span className="font-semibold text-ink">[2] Product Roadmap Sync</span>
                  <span className="text-ledger-green font-semibold">02 Feb · 08:20</span>
                </div>
                <p className="font-body text-ink/80 italic">
                  "The initial roadmap targeted late June, but we agreed to revisit the timeline once the microservice migration is completed."
                </p>
              </div>
            </div>
          </div>

          {/* CTA hint */}
          <div className="text-center pt-2">
            <Link
              to="/app/ask"
              className="text-xs font-body font-semibold text-ledger-green hover:underline inline-flex items-center gap-1"
            >
              <span>Try asking your own recordings</span>
              <span>→</span>
            </Link>
          </div>

        </div>

      </div>
    </section>
  );
}
