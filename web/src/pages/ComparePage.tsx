import { allModules, modulesMap } from '../data';
import { CaveatBanner } from '../components/CaveatBanner';
import { ChartCard } from '../components/ChartCard';
import { useIsDark } from '../hooks/useIsDark';

export function ComparePage() {
  const isDark = useIsDark();
  const batch = modulesMap.batch;
  const dist = modulesMap.distributed;
  const rt = modulesMap.realtime;

  const labelColor = isDark ? '#cbd5e1' : '#000000';
  const splitLineColor = isDark ? '#1e293b' : '#e2e8f0';

  const regCompareOption = {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    legend: { top: 0, textStyle: { color: labelColor }, itemStyle: { opacity: 1 } },
    grid: { left: 55, right: 25, top: 40, bottom: 35 },
    xAxis: {
      type: 'category',
      data: ['Batch (No DRG)', 'Distributed (80/20)', 'Real-Time (2024)'],
      axisLabel: { interval: 0, fontSize: 11, color: labelColor },
    },
    yAxis: {
      name: 'R² Score',
      nameTextStyle: { color: labelColor },
      axisLabel: { color: labelColor },
      type: 'value',
      min: 0,
      max: 1,
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    series: [
      {
        name: 'Multiple Linear Regression R²',
        type: 'bar',
        barWidth: 44,
        data: [
          { value: batch.regression.models[1].r2, itemStyle: { color: batch.color } },
          { value: dist.regression.models[1].r2, itemStyle: { color: dist.color } },
          { value: rt.regression.models[1].r2, itemStyle: { color: rt.color } },
        ],
      },
    ],
  };

  const dtCompareOption = {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    legend: { top: 0, textStyle: { color: labelColor }, itemStyle: { opacity: 1 } },
    grid: { left: 55, right: 25, top: 40, bottom: 35 },
    xAxis: {
      type: 'category',
      data: ['Batch Tuned', 'Distributed Tuned', 'Real-Time Temporal'],
      axisLabel: { interval: 0, fontSize: 11, color: labelColor },
    },
    yAxis: {
      name: 'Score (%)',
      nameTextStyle: { color: labelColor },
      axisLabel: { color: labelColor },
      type: 'value',
      min: 0,
      max: 100,
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    series: [
      {
        name: 'Test Accuracy (%)',
        type: 'bar',
        itemStyle: { color: '#0891b2' },
        data: allModules.map((m) => ({
          value: Number((m.classification.metrics.testAccuracy * 100).toFixed(2)),
          itemStyle: { color: m.color },
        })),
      },
      {
        name: 'Weighted F1 (%)',
        type: 'bar',
        itemStyle: { color: '#64748b', opacity: 0.65 },
        data: allModules.map((m) => ({
          value: Number((m.classification.metrics.weightedF1 * 100).toFixed(2)),
          itemStyle: { color: m.color, opacity: 0.5 },
        })),
      },
    ],
  };

  const latencyOption = {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    legend: { top: 0, textStyle: { color: labelColor } },
    grid: { left: 55, right: 25, top: 40, bottom: 35 },
    xAxis: { type: 'category', data: ['COUNT', 'AGGREGATION', 'JOIN'], axisLabel: { color: labelColor } },
    yAxis: {
      name: 'Avg Latency (ms)',
      nameTextStyle: { color: labelColor },
      axisLabel: { color: labelColor },
      type: 'value',
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    series: [
      {
        name: 'Batch PostgreSQL (Single Node)',
        type: 'bar',
        itemStyle: { color: batch.color },
        data: ['COUNT', 'AGGREGATION', 'JOIN'].map(
          (q) => batch.benchmark.queries.find((x) => x.name === q)?.avg ?? 0
        ),
      },
      {
        name: 'Distributed Citus (2 Workers, 32 Shards)',
        type: 'bar',
        itemStyle: { color: dist.color },
        data: ['COUNT', 'AGGREGATION', 'JOIN'].map(
          (q) => dist.benchmark.queries.find((x) => x.name === q)?.avg ?? 0
        ),
      },
    ],
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-black dark:text-white">Cross-Module Comparison</h1>
        <p className="text-sm text-slate-700 dark:text-slate-400 mt-1">
          Side-by-side comparison of Regression, Decision Tree, and Query Latency across all 3 architectures.
        </p>
      </div>

      <CaveatBanner
        items={[
          'Feature Set Difference (Regression): Batch MLR excluded DRG codes (R² = 0.0344), whereas Distributed (R² = 0.8485) and Real-Time (R² = 0.8486) included DRG codes.',
          'Split Strategy Difference: Batch & Distributed used an 80/20 random split; Real-Time used a strict 2022–2023 → 2024 temporal holdout (explaining 64.15% temporal DT accuracy vs. 79.52% random-split accuracy).',
          'Benchmark Scope (Part J): Single-node PostgreSQL vs. 2-worker Citus Docker timings reflect database-side execution on different SQL queries and hardware configurations.',
        ]}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <ChartCard
          key={`compare-reg-${isDark}`}
          title="Multiple Linear Regression R² Comparison"
          subtitle="Demonstrates the massive predictive impact of DRG codes"
          option={regCompareOption}
        />
        <ChartCard
          key={`compare-dt-${isDark}`}
          title="Decision Tree Accuracy & Weighted F1"
          subtitle="Random 80/20 split vs. 2024 temporal holdout"
          option={dtCompareOption}
        />
      </div>

      <ChartCard
        key={`compare-lat-${isDark}`}
        title="Batch PostgreSQL vs. Distributed Citus Query Latency (Avg ms)"
        subtitle="5-run EXPLAIN ANALYZE average (excluding planning time)"
        option={latencyOption}
        height={360}
      />
    </div>
  );
}
