export function ShardGrid({
  shards,
}: {
  shards: { worker: string; factShards: number; summaryShards: number }[];
}) {
  return (
    <div className="glass-card p-5">
      <h3 className="text-sm font-bold text-black dark:text-slate-100 mb-1">
        Citus 32-Shard Cluster Distribution
      </h3>
      <p className="text-xs text-slate-600 dark:text-slate-400 mb-4">
        Balanced hash distribution across 2 active worker nodes (16 fact + 16 summary shards each)
      </p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {shards.map((s) => (
          <div key={s.worker} className="rounded-xl border border-emerald-500/40 bg-emerald-50 dark:bg-emerald-500/5 p-4">
            <div className="flex items-center justify-between mb-3">
              <span className="font-semibold text-emerald-800 dark:text-emerald-300 text-sm">{s.worker}</span>
              <span className="text-xs font-mono-num text-black dark:text-slate-300">
                {s.factShards} Fact · {s.summaryShards} Summary
              </span>
            </div>
            <div className="grid grid-cols-8 gap-1.5">
              {Array.from({ length: s.factShards }).map((_, i) => (
                <div
                  key={i}
                  title={`${s.worker} — Fact Shard #${i + 1}`}
                  className="h-4 rounded bg-emerald-500/40 border border-emerald-400/50 hover:bg-emerald-400/70 transition-colors"
                />
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
