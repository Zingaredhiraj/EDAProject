import { findingsData, modulesMap } from '../data';
import { ChartCard } from '../components/ChartCard';
import { SourceTag } from '../components/SourceTag';
import { useIsDark } from '../hooks/useIsDark';

export function InsightsPage() {
  const isDark = useIsDark();
  const unseen = modulesMap.realtime.regression.seenVsUnseenDrg!;

  const labelColor = isDark ? '#cbd5e1' : '#000000';
  const splitLineColor = isDark ? '#1e293b' : '#e2e8f0';

  const unseenOption = {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    grid: { left: 70, right: 25, top: 30, bottom: 35 },
    xAxis: {
      type: 'category',
      data: ['Seen DRGs (33,168 rows)', 'Unseen DRGs (165 rows / 31 DRGs)'],
      axisLabel: { color: labelColor },
    },
    yAxis: {
      name: 'Mean Absolute Error ($)',
      nameTextStyle: { color: labelColor },
      axisLabel: { color: labelColor },
      type: 'value',
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    series: [
      {
        type: 'bar',
        barWidth: 64,
        data: [
          { value: unseen.seenMae, itemStyle: { color: '#059669', borderRadius: [6, 6, 0, 0] } },
          { value: unseen.unseenMae, itemStyle: { color: '#e11d48', borderRadius: [6, 6, 0, 0] } },
        ],
      },
    ],
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-black dark:text-white">Key Insights &amp; Lessons Learned</h1>
        <p className="text-sm text-slate-700 dark:text-slate-400 mt-1">
          The Seen vs. Unseen DRG generalization finding plus all 10 OLAP Analytical Findings.
        </p>
      </div>

      {/* Spotlight */}
      <div className="glass-card p-6 border border-amber-400/60 dark:border-amber-500/40 bg-amber-50/70 dark:bg-amber-500/5 space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h2 className="text-lg font-bold text-amber-900 dark:text-amber-300">
            Spotlight: Seen vs. Unseen DRG Generalization (5.25× Error Spike)
          </h2>
          <SourceTag source={unseen.source} />
        </div>
        <p className="text-sm text-black dark:text-slate-300">
          On the 2024 temporal holdout, Multiple Linear Regression achieves{' '}
          <span className="font-mono-num font-bold text-emerald-700 dark:text-emerald-400">${unseen.seenMae.toLocaleString()}</span> MAE
          for the 433 DRG categories seen during 2022–2023 training, but jumps to{' '}
          <span className="font-mono-num font-bold text-rose-700 dark:text-rose-400">${unseen.unseenMae.toLocaleString()}</span> MAE across 31 newly introduced DRG categories.
        </p>
        <ChartCard
          key={`unseen-drg-${isDark}`}
          title="Seen vs. Unseen DRG Mean Absolute Error ($)"
          option={unseenOption}
          height={280}
          source={unseen.source}
        />
      </div>

      {/* 10 Analytical Findings */}
      <div className="space-y-4">
        <h2 className="text-xl font-bold text-black dark:text-white">10 Analytical Findings (Part F — OLAP)</h2>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {findingsData.map((f) => (
            <div key={f.id} className="glass-card p-5 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <h3 className="text-base font-bold text-black dark:text-white">{f.title}</h3>
                <SourceTag source={f.source} />
              </div>
              <p className="text-xs text-cyan-800 dark:text-cyan-300 font-semibold">{f.businessQuestion}</p>
              {f.table.headers.length > 0 && (
                <div className="overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-800">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-100 dark:bg-slate-900/70 text-black dark:text-slate-400">
                      <tr>
                        {f.table.headers.map((h) => (
                          <th key={h} className="px-2.5 py-1.5 font-semibold">{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-200 dark:divide-slate-800/60">
                      {f.table.rows.slice(0, 10).map((row, idx) => (
                        <tr key={idx}>
                          {row.map((cell, cIdx) => (
                            <td key={cIdx} className="px-2.5 py-1.5 text-black dark:text-slate-200 font-mono-num">{cell}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              <p className="text-xs text-slate-900 dark:text-slate-300"><b className="text-black dark:text-slate-100">Interpretation:</b> {f.interpretation}</p>
              <p className="text-xs text-slate-700 dark:text-slate-400"><b className="text-black dark:text-slate-200">Recommendation:</b> {f.recommendation}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
