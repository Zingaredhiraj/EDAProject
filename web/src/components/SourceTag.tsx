import { FileText } from 'lucide-react';

export function SourceTag({ source }: { source: string }) {
  return (
    <span
      title={`Source: ${source}`}
      className="inline-flex items-center gap-1 rounded-md border border-slate-300 dark:border-slate-700/50 bg-slate-100 dark:bg-slate-800/40 px-1.5 py-0.5 text-[10px] font-mono text-slate-700 dark:text-slate-400 hover:text-black dark:hover:text-slate-200 transition-colors cursor-help no-print"
    >
      <FileText className="h-2.5 w-2.5 shrink-0" />
      <span className="max-w-[140px] truncate">{source.split('/').pop()}</span>
    </span>
  );
}
