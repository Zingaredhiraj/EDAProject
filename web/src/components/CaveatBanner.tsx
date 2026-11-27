import { AlertTriangle } from 'lucide-react';

interface CaveatBannerProps {
  title?: string;
  items: string[];
}

export function CaveatBanner({ title = 'Methodological Guardrails (Not Like-for-Like)', items }: CaveatBannerProps) {
  return (
    <div className="rounded-xl border border-amber-400/60 dark:border-amber-500/30 bg-amber-50 dark:bg-amber-500/10 p-4 text-sm">
      <div className="flex items-center gap-2 font-semibold text-amber-900 dark:text-amber-300 mb-1.5">
        <AlertTriangle className="h-4 w-4 shrink-0" />
        <span>{title}</span>
      </div>
      <ul className="list-disc pl-5 space-y-1 text-black dark:text-slate-300 text-xs sm:text-sm">
        {items.map((item, idx) => (
          <li key={idx}>{item}</li>
        ))}
      </ul>
    </div>
  );
}
