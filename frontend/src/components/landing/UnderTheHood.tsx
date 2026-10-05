import { Badge } from '@/components/ui/badge';

const PIPELINE_NODES = [
  { step: '01', title: 'Whisper ASR', desc: 'Audio to timestamped text' },
  { step: '02', title: '4-Stage LLaMA', desc: 'Summary, decisions, tasks' },
  { step: '03', title: 'Embeddings', desc: '768-dim normalized vectors' },
  { step: '04', title: 'TiDB Vector', desc: 'Cosine similarity search' },
  { step: '05', title: 'Grounded Answer', desc: 'Answers with exact citations' },
];

const PRINCIPLES = [
  {
    title: 'Grounded, not guessed',
    desc: 'The model has strict instructions to answer strictly using the retrieved transcript excerpts. Outside knowledge is forbidden.',
  },
  {
    title: 'Citations with timestamps',
    desc: 'Every single claim links back to the meeting title, calendar date, and exact seconds where the words were spoken.',
  },
  {
    title: 'Honest "not found"',
    desc: 'If similarity drops below the threshold, the system returns "not found" immediately without spending LLM tokens on hallucinations.',
  },
];

export default function UnderTheHood() {
  return (
    <section id="architecture" className="py-24 sm:py-32 border-t border-hairline/60 bg-paper scroll-mt-12">
      <div className="max-w-6xl mx-auto px-6">
        
        {/* Header */}
        <div className="max-w-2xl mb-16 sm:mb-20 space-y-4">
          <Badge
            variant="outline"
            className="text-xs uppercase tracking-widest font-mono py-1 px-3 border-hairline bg-paper-dark text-slate font-medium"
          >
            Engineering Architecture
          </Badge>
          <h2 className="font-display text-3xl sm:text-5xl font-medium tracking-tight text-ink">
            Under the hood
          </h2>
          <p className="font-body text-slate text-base sm:text-lg leading-relaxed">
            An enterprise-grade, dual-service architecture designed for deterministic meeting memory and zero hallucination.
          </p>
        </div>

        {/* Pipeline Diagram (Horizontal on desktop, stacked on mobile) */}
        <div className="mb-16">
          <div className="grid grid-cols-1 md:grid-cols-5 gap-4 relative">
            {PIPELINE_NODES.map((node, i) => (
              <div
                key={node.step}
                className="p-5 rounded-xl border border-hairline bg-paper-dark/30 hover:bg-paper-dark/60 transition-colors relative flex flex-col justify-between"
              >
                <div>
                  <div className="font-mono text-xs text-ledger-green font-bold mb-2">
                    {node.step}
                  </div>
                  <h3 className="font-display text-base font-semibold text-ink mb-1">
                    {node.title}
                  </h3>
                  <p className="font-body text-xs text-slate">
                    {node.desc}
                  </p>
                </div>
                {i < PIPELINE_NODES.length - 1 && (
                  <div className="hidden md:block absolute -right-3 top-1/2 -translate-y-1/2 z-10 text-hairline">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" className="text-slate/40">
                      <polyline points="9 18 15 12 9 6"></polyline>
                    </svg>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Three Principle Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {PRINCIPLES.map((p) => (
            <div
              key={p.title}
              className="p-6 rounded-2xl border border-hairline bg-paper shadow-2xs hover:shadow-sm transition-shadow"
            >
              <div className="w-8 h-8 rounded-full bg-ledger-green/10 text-ledger-green flex items-center justify-center font-mono font-bold text-sm mb-4">
                ✓
              </div>
              <h3 className="font-display text-lg font-bold text-ink mb-2">
                {p.title}
              </h3>
              <p className="font-body text-sm text-slate leading-relaxed">
                {p.desc}
              </p>
            </div>
          ))}
        </div>

        {/* Built With Tech Strip */}
        <div className="mt-16 pt-8 border-t border-hairline/60 flex flex-wrap items-center justify-between gap-4 text-xs font-mono text-slate">
          <span className="font-semibold uppercase tracking-wider text-ink/70">Engineered with:</span>
          <div className="flex flex-wrap items-center gap-6">
            <span>Spring Boot 3.3</span>
            <span>·</span>
            <span>FastAPI Python</span>
            <span>·</span>
            <span>Groq Whisper & LLaMA 3.3</span>
            <span>·</span>
            <span>TiDB Cloud Vector</span>
            <span>·</span>
            <span>React 18 + Vite</span>
          </div>
        </div>

      </div>
    </section>
  );
}
