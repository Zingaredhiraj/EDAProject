import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import { ArrowRight, PlayCircle } from 'lucide-react';
import { allModules, overviewData } from '../data';
import { KpiCounter } from '../components/KpiCounter';
import { PipelineDiagram } from '../components/PipelineDiagram';

export function HomePage() {
  const ds = overviewData.dataset;

  return (
    <div className="space-y-8">
      {/* Hero */}
      <motion.section
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        className="glass-card p-6 sm:p-8 relative overflow-hidden"
      >
        <div className="max-w-3xl space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-50 dark:bg-cyan-500/10 border border-cyan-600/30 dark:border-cyan-500/30 text-cyan-900 dark:text-cyan-300 text-xs font-semibold">
            CMS Medicare Inpatient Analytics · 2022–2024
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-black dark:text-white">
            Three Data Warehouse Architectures, One Curated 100K Dataset.
          </h1>
          <p className="text-sm sm:text-base text-slate-800 dark:text-slate-300 leading-relaxed">
            Experimental outputs from <span className="text-cyan-800 dark:text-cyan-400 font-semibold">Batch PostgreSQL</span>,{' '}
            <span className="text-emerald-800 dark:text-emerald-400 font-semibold">Distributed Citus + Spark</span>, and{' '}
            <span className="text-amber-800 dark:text-amber-400 font-semibold">Real-Time Kafka → ClickHouse</span> — covering
            OLAP findings, regression diagnostics, association rules, decision trees, and query benchmarks.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <Link
              to="/walkthrough"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-slate-900 hover:bg-slate-800 dark:bg-cyan-500 dark:hover:bg-cyan-400 text-white dark:text-slate-950 font-bold text-sm transition-colors"
            >
              <PlayCircle className="h-4 w-4" />
              Start 5-Min Walkthrough
            </Link>
            <Link
              to="/compare"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-black dark:text-slate-100 font-semibold text-sm transition-colors"
            >
              Compare All 3 Modules
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </motion.section>

      {/* Global KPIs */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCounter label="Curated Records" value={ds.totalRecords.toLocaleString()} unit="rows" source={ds.source} accentColor="#0891b2" />
        <KpiCounter label="Total Discharges" value={ds.totalDischarges.toLocaleString()} unit="2022–2024" source={ds.source} accentColor="#059669" />
        <KpiCounter label="Unique Providers" value={ds.uniqueProviders.toLocaleString()} unit="hospitals (CCN)" source={ds.source} accentColor="#d97706" />
        <KpiCounter label="Source Files Indexed" value="328" unit="100% mapped" />
      </section>

      {/* 3 Architecture Cards */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {allModules.map((mod, idx) => (
          <motion.div
            key={mod.id}
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: idx * 0.08 }}
            className="glass-card p-5 flex flex-col justify-between gap-4 border-t-4"
            style={{ borderTopColor: mod.color }}
          >
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold uppercase tracking-wider" style={{ color: mod.color }}>
                  {mod.id}
                </span>
                <span className="text-[11px] font-mono text-slate-600 dark:text-slate-400">{mod.charts.length} charts</span>
              </div>
              <h2 className="text-lg font-bold text-black dark:text-white">{mod.name}</h2>
              <p className="text-xs text-slate-700 dark:text-slate-400">{mod.tagline}</p>
              <div className="grid grid-cols-2 gap-2 pt-2">
                {mod.kpis.slice(1, 3).map((k) => (
                  <div key={k.label} className="rounded-lg bg-slate-100 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 p-2.5">
                    <div className="text-[10px] text-slate-600 dark:text-slate-400 truncate">{k.label}</div>
                    <div className="text-sm font-bold font-mono-num text-black dark:text-white">{k.value}</div>
                  </div>
                ))}
              </div>
            </div>
            <Link
              to={`/${mod.id}`}
              className="inline-flex items-center justify-between px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-xs font-semibold text-white transition-colors"
            >
              <span>Explore {mod.name}</span>
              <ArrowRight className="h-3.5 w-3.5" style={{ color: mod.color }} />
            </Link>
          </motion.div>
        ))}
      </section>

      {/* Live Pipeline Preview */}
      <section className="space-y-3">
        <h2 className="text-base font-bold text-black dark:text-white">Real-Time Streaming Pipeline Preview</h2>
        <PipelineDiagram moduleId="realtime" />
      </section>
    </div>
  );
}
