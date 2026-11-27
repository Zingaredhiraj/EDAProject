import { motion, useReducedMotion } from 'framer-motion';
import type { ModuleId } from '../types/dw';

const PIPELINES: Record<ModuleId, { nodes: string[]; accent: string; subtitle: string }> = {
  batch: {
    nodes: ['CMS 2022–2024 CSVs', 'Python Curation (100K)', 'PostgreSQL Star Schema', 'scikit-learn / mlxtend'],
    accent: '#06b6d4',
    subtitle: 'Offline Batch ETL → Single-Node PostgreSQL (medicare_hospital_dw)',
  },
  distributed: {
    nodes: ['Curated 100K Dataset', 'Citus Coordinator', 'Worker 1 & 2 (32 Shards)', 'Apache Spark + ML'],
    accent: '#10b981',
    subtitle: 'Distributed Hash-Sharded Cluster (1 Coordinator + 2 Active Workers)',
  },
  realtime: {
    nodes: ['Kafka Producer', 'Spark Structured Streaming', 'ClickHouse (realtime_dw)', '2024 Temporal Validation'],
    accent: '#f59e0b',
    subtitle: 'Event Streaming Pipeline → Real-Time OLAP & Out-of-Time ML',
  },
};

export function PipelineDiagram({ moduleId }: { moduleId: ModuleId }) {
  const prefersReduced = useReducedMotion();
  const cfg = PIPELINES[moduleId];

  return (
    <div className="glass-card p-5">
      <div className="text-xs font-medium text-slate-600 dark:text-slate-400 mb-4">{cfg.subtitle}</div>
      <div className="flex flex-col md:flex-row items-center justify-between gap-3">
        {cfg.nodes.map((node, idx) => (
          <div key={node} className="flex flex-col md:flex-row items-center gap-3 w-full md:w-auto flex-1">
            <div
              className="w-full md:w-auto flex-1 rounded-xl border px-3.5 py-3 text-center text-xs sm:text-sm font-semibold bg-slate-50 dark:bg-slate-900/60"
              style={{ borderColor: `${cfg.accent}88` }}
            >
              <div className="text-[10px] uppercase tracking-wider font-bold mb-0.5" style={{ color: cfg.accent }}>
                Stage {idx + 1}
              </div>
              <div className="text-black dark:text-slate-100">{node}</div>
            </div>
            {idx < cfg.nodes.length - 1 && (
              <div className="relative flex items-center justify-center w-6 h-6 md:w-10 md:h-4 shrink-0">
                <div className="hidden md:block w-full h-0.5 bg-slate-300 dark:bg-slate-700" />
                <div className="md:hidden h-full w-0.5 bg-slate-300 dark:bg-slate-700" />
                {!prefersReduced && (
                  <motion.span
                    className="absolute h-2 w-2 rounded-full"
                    style={{ backgroundColor: cfg.accent }}
                    animate={{ x: [-12, 12], opacity: [0.2, 1, 0.2] }}
                    transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut' }}
                  />
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
