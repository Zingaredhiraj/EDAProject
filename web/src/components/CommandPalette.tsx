import { useEffect, useState } from 'react';
import { Command } from 'cmdk';
import { useNavigate } from 'react-router-dom';
import { FileText, Compass, Search, Layers } from 'lucide-react';
import { manifestData } from '../data';

const NAV_ITEMS = [
  { label: 'Home — Executive Overview', route: '/' },
  { label: 'Dataset & Star Schema Explorer', route: '/data' },
  { label: 'Batch Data Warehouse (PostgreSQL)', route: '/batch' },
  { label: 'Distributed Data Warehouse (Citus + Spark)', route: '/distributed' },
  { label: 'Real-Time Data Warehouse (Kafka + ClickHouse)', route: '/realtime' },
  { label: 'Cross-Module Comparison & Guardrails', route: '/compare' },
  { label: 'Key Insights & Seen vs. Unseen DRG', route: '/insights' },
  { label: 'Reports & 100% File Index', route: '/reports' },
  { label: 'Guided Presentation Walkthrough', route: '/walkthrough' },
];

export function CommandPalette() {
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if ((e.key === 'k' || e.key === 'K') && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        setOpen((o) => !o);
      }
    };
    window.addEventListener('keydown', down);
    return () => window.removeEventListener('keydown', down);
  }, []);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-start justify-center pt-[15vh] p-4"
      onClick={() => setOpen(false)}
    >
      <div
        className="w-full max-w-xl glass-card overflow-hidden shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <Command className="bg-transparent text-black dark:text-slate-100">
          <div className="flex items-center border-b border-slate-200 dark:border-slate-800 px-3">
            <Search className="h-4 w-4 text-slate-500 dark:text-slate-400 mr-2" />
            <Command.Input
              placeholder="Jump to page, module, or source file..."
              className="w-full py-3 bg-transparent text-sm outline-none text-black dark:text-slate-100 placeholder:text-slate-500"
              autoFocus
            />
          </div>
          <Command.List className="max-h-80 overflow-y-auto p-2 space-y-1">
            <Command.Empty className="py-6 text-center text-xs text-slate-600 dark:text-slate-400">
              No matching page or file found.
            </Command.Empty>
            <Command.Group heading="Pages" className="text-[11px] font-semibold text-slate-600 dark:text-slate-400 px-2 py-1">
              {NAV_ITEMS.map((item) => (
                <Command.Item
                  key={item.route}
                  onSelect={() => {
                    navigate(item.route);
                    setOpen(false);
                  }}
                  className="flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-black dark:text-slate-100 cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800/70 aria-selected:bg-slate-100 dark:aria-selected:bg-slate-800"
                >
                  <Compass className="h-4 w-4 text-cyan-700 dark:text-cyan-400" />
                  <span>{item.label}</span>
                </Command.Item>
              ))}
            </Command.Group>
            <Command.Group heading="Source Files (Sample)" className="text-[11px] font-semibold text-slate-600 dark:text-slate-400 px-2 py-1">
              {manifestData.slice(0, 40).map((f) => (
                <Command.Item
                  key={f.path}
                  onSelect={() => {
                    navigate('/reports');
                    setOpen(false);
                  }}
                  className="flex items-center justify-between gap-2 px-3 py-1.5 rounded-lg text-xs text-black dark:text-slate-100 cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800/70 aria-selected:bg-slate-100 dark:aria-selected:bg-slate-800"
                >
                  <span className="flex items-center gap-2 truncate">
                    <FileText className="h-3.5 w-3.5 text-slate-500 dark:text-slate-400 shrink-0" />
                    <span className="truncate">{f.name}</span>
                  </span>
                  <span className="inline-flex items-center gap-1 text-[10px] uppercase px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-800 text-black dark:text-slate-300">
                    <Layers className="h-2.5 w-2.5" />
                    {f.module}
                  </span>
                </Command.Item>
              ))}
            </Command.Group>
          </Command.List>
        </Command>
      </div>
    </div>
  );
}
