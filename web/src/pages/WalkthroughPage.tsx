import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronLeft, ChevronRight, ExternalLink } from 'lucide-react';
import { walkthroughData } from '../data';

export function WalkthroughPage() {
  const [idx, setIdx] = useState(0);
  const current = walkthroughData[idx];

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowRight') setIdx((i) => Math.min(walkthroughData.length - 1, i + 1));
      if (e.key === 'ArrowLeft') setIdx((i) => Math.max(0, i - 1));
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  return (
    <div className="max-w-3xl mx-auto space-y-6 py-4">
      <div className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-400">
        <span>Guided Presentation Mode · Use ← / → keys</span>
        <span className="font-mono-num">Step {current.step} of {walkthroughData.length}</span>
      </div>

      {/* Progress Bar */}
      <div className="h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
        <div
          className="h-full bg-gradient-to-r from-cyan-600 via-emerald-600 to-amber-500 transition-all duration-300"
          style={{ width: `${((idx + 1) / walkthroughData.length) * 100}%` }}
        />
      </div>

      {/* Slide Card */}
      <div className="glass-card p-6 sm:p-10 space-y-5 min-h-[280px] flex flex-col justify-between">
        <div className="space-y-3">
          <div className="text-xs font-bold uppercase tracking-wider text-cyan-800 dark:text-cyan-400">
            Slide {current.step}
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-black dark:text-white">{current.title}</h1>
          <p className="text-base text-slate-800 dark:text-slate-300 leading-relaxed">{current.summary}</p>
        </div>

        <div className="flex items-center justify-between pt-4 border-t border-slate-200 dark:border-slate-800">
          <Link
            to={current.route}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-cyan-800 dark:text-cyan-400 hover:underline"
          >
            Open Live View ({current.route})
            <ExternalLink className="h-3.5 w-3.5" />
          </Link>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setIdx((i) => Math.max(0, i - 1))}
              disabled={idx === 0}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 text-xs font-semibold text-black dark:text-slate-100 disabled:opacity-40 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <ChevronLeft className="h-4 w-4" /> Prev
            </button>
            <button
              onClick={() => setIdx((i) => Math.min(walkthroughData.length - 1, i + 1))}
              disabled={idx === walkthroughData.length - 1}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-900 dark:bg-cyan-500 text-white dark:text-slate-950 text-xs font-bold disabled:opacity-40 hover:bg-slate-800 dark:hover:bg-cyan-400"
            >
              Next <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
