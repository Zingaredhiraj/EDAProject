import { useEffect, useState, type ReactNode } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  Database,
  FileArchive,
  GitCompare,
  Home,
  Lightbulb,
  Menu,
  Moon,
  PlayCircle,
  Printer,
  Search,
  Server,
  Sun,
  X,
} from 'lucide-react';
import { CommandPalette } from './CommandPalette';

const NAV = [
  { to: '/', label: 'Overview', icon: Home },
  { to: '/data', label: 'Data & Schema', icon: Database },
  { to: '/batch', label: 'Batch DW', icon: Server, dot: '#06b6d4' },
  { to: '/distributed', label: 'Distributed DW', icon: BarChart3, dot: '#10b981' },
  { to: '/realtime', label: 'Real-Time DW', icon: Activity, dot: '#f59e0b' },
  { to: '/compare', label: 'Compare', icon: GitCompare },
  { to: '/insights', label: 'Insights', icon: Lightbulb },
  { to: '/reports', label: 'Reports & Files', icon: FileArchive },
  { to: '/walkthrough', label: 'Walkthrough', icon: PlayCircle },
];

export function Layout({ children }: { children: ReactNode }) {
  const [dark, setDark] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { pathname } = useLocation();

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
  }, [dark]);

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-white dark:bg-[#060b16] text-black dark:text-slate-100">
      <CommandPalette />

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 border-r border-slate-200 dark:border-slate-800/70 bg-slate-50 dark:bg-slate-950/95 backdrop-blur-xl p-4 flex flex-col justify-between transition-transform lg:static lg:translate-x-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div>
          <div className="flex items-center justify-between mb-6 px-2">
            <div>
              <div className="text-sm font-extrabold tracking-tight text-black dark:text-white">
                MediMetrics <span className="text-cyan-700 dark:text-cyan-400">DW</span>
              </div>
              <div className="text-[11px] text-slate-600 dark:text-slate-400">CMS 2022–2024 · 100K</div>
            </div>
            <button
              onClick={() => setMobileOpen(false)}
              className="lg:hidden p-1 text-slate-600 hover:text-black dark:text-slate-400 dark:hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          <nav className="space-y-1">
            {NAV.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center justify-between px-3 py-2 rounded-xl text-sm font-medium transition-colors ${
                      isActive
                        ? 'bg-slate-900 text-white dark:bg-slate-800/90 dark:text-white shadow-sm'
                        : 'text-slate-700 hover:text-black hover:bg-slate-200/70 dark:text-slate-400 dark:hover:text-slate-100 dark:hover:bg-slate-900/60'
                    }`
                  }
                >
                  <span className="flex items-center gap-2.5">
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </span>
                  {item.dot && (
                    <span
                      className="h-2 w-2 rounded-full"
                      style={{ backgroundColor: item.dot }}
                    />
                  )}
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="space-y-2 pt-4 border-t border-slate-200 dark:border-slate-800/70 text-xs text-slate-600 dark:text-slate-400">
          <div className="px-2">Press <kbd className="px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-800 text-black dark:text-slate-200 font-mono">Ctrl+K</kbd> to jump</div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 border-b border-slate-200 dark:border-slate-800/60 bg-white/90 dark:bg-slate-950/75 backdrop-blur-md px-4 sm:px-6 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-lg border border-slate-300 dark:border-slate-800 text-black dark:text-slate-300"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="text-xs sm:text-sm font-semibold text-black dark:text-slate-300">
              Medicare Inpatient Data Warehouse · Complete Results Portal
            </span>
          </div>

          <div className="flex items-center gap-2 no-print">
            <button
              onClick={() => window.dispatchEvent(new KeyboardEvent('keydown', { key: 'k', ctrlKey: true }))}
              className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs rounded-lg border border-slate-300 dark:border-slate-800 text-black dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800/60"
            >
              <Search className="h-3.5 w-3.5" />
              <span>Search</span>
              <kbd className="text-[10px] text-slate-600 dark:text-slate-400 font-mono">⌘K</kbd>
            </button>
            <button
              onClick={() => window.print()}
              title="Print summary"
              className="p-1.5 rounded-lg border border-slate-300 dark:border-slate-800 text-black dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800/60"
            >
              <Printer className="h-4 w-4" />
            </button>
            <button
              onClick={() => setDark((d) => !d)}
              title="Toggle Dark / Light theme"
              className="p-1.5 rounded-lg border border-slate-300 dark:border-slate-800 text-black dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800/60"
            >
              {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
