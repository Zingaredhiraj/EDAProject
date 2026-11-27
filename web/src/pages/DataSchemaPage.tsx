import { overviewData } from '../data';
import { KpiCounter } from '../components/KpiCounter';
import { SourceTag } from '../components/SourceTag';

export function DataSchemaPage() {
  const { dataset, starSchema } = overviewData;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-black dark:text-white">Dataset &amp; Star Schema Explorer</h1>
        <p className="text-sm text-slate-700 dark:text-slate-400 mt-1">
          Curated CMS Medicare Inpatient Hospital Data (2022–2024) modeled into a 5-table Star Schema.
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCounter label="Total Records" value={dataset.totalRecords.toLocaleString()} source={dataset.source} />
        <KpiCounter label="Columns" value={String(dataset.totalColumns)} source={dataset.source} />
        <KpiCounter label="Unique Providers" value={dataset.uniqueProviders.toLocaleString()} source={dataset.source} />
        <KpiCounter label="Top States" value={dataset.topStates.join(', ')} source={dataset.source} />
      </div>

      {/* Star Schema Visual */}
      <div className="glass-card p-6 space-y-5">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-black dark:text-white">
            Dimensional Star Schema (<code className="font-mono text-cyan-800 dark:text-cyan-300">dw</code>)
          </h2>
          <SourceTag source={dataset.source} />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 items-center">
          <div className="space-y-4">
            {starSchema.dimensions.slice(0, 2).map((d) => (
              <div key={d.name} className="rounded-xl border border-cyan-500/40 bg-cyan-50 dark:bg-cyan-500/5 p-4">
                <div className="font-mono text-sm font-bold text-cyan-900 dark:text-cyan-300">{d.name}</div>
                <div className="text-[11px] font-mono text-slate-600 dark:text-slate-400 mt-1">PK: {d.key}</div>
                <ul className="mt-2 text-xs text-slate-800 dark:text-slate-300 space-y-0.5 font-mono">
                  {d.attributes.map((a) => (
                    <li key={a}>• {a}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>

          <div className="rounded-2xl border-2 border-emerald-600/50 bg-emerald-50 dark:bg-emerald-500/10 p-5 text-center space-y-3">
            <div className="text-xs uppercase tracking-wider text-emerald-800 dark:text-emerald-300 font-semibold">Central Fact Table</div>
            <div className="font-mono text-lg font-extrabold text-black dark:text-white">{starSchema.factTable.name}</div>
            <div className="text-xs font-mono-num text-slate-700 dark:text-slate-300">{starSchema.factTable.rows.toLocaleString()} rows</div>
            <div className="text-left text-xs font-mono text-black dark:text-slate-200 space-y-1 pt-2 border-t border-emerald-500/30">
              {starSchema.factTable.measures.map((m) => (
                <div key={m}>Σ {m}</div>
              ))}
              {starSchema.factTable.flags.map((f) => (
                <div key={f} className="text-amber-800 dark:text-amber-300">⚑ {f}</div>
              ))}
            </div>
          </div>

          <div className="space-y-4">
            {starSchema.dimensions.slice(2, 4).map((d) => (
              <div key={d.name} className="rounded-xl border border-cyan-500/40 bg-cyan-50 dark:bg-cyan-500/5 p-4">
                <div className="font-mono text-sm font-bold text-cyan-900 dark:text-cyan-300">{d.name}</div>
                <div className="text-[11px] font-mono text-slate-600 dark:text-slate-400 mt-1">PK: {d.key}</div>
                <ul className="mt-2 text-xs text-slate-800 dark:text-slate-300 space-y-0.5 font-mono">
                  {d.attributes.map((a) => (
                    <li key={a}>• {a}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
