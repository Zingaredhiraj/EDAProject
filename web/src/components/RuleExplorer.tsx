import { useMemo, useState } from 'react';
import type { ColumnDef } from '@tanstack/react-table';
import type { AssociationRule, DWModule } from '../types/dw';
import { ChartCard } from './ChartCard';
import { DataTable } from './DataTable';
import { useIsDark } from '../hooks/useIsDark';

export function RuleExplorer({ mod }: { mod: DWModule }) {
  const isDark = useIsDark();
  const hasFpGrowth = Boolean(mod.rules.fpgrowth);
  const [algo, setAlgo] = useState<'apriori' | 'fpgrowth'>('apriori');
  const [minConf, setMinConf] = useState(0.5);
  const [minLift, setMinLift] = useState(1.0);

  const activeSet = algo === 'fpgrowth' && mod.rules.fpgrowth ? mod.rules.fpgrowth : mod.rules.apriori;

  const filteredRules = useMemo(
    () => activeSet.rules.filter((r) => r.confidence >= minConf && r.lift >= minLift),
    [activeSet, minConf, minLift]
  );

  const columns: ColumnDef<AssociationRule, unknown>[] = [
    {
      accessorKey: 'antecedents',
      header: 'Antecedent (IF)',
      cell: (info) => <span className="font-medium text-black dark:text-slate-100">{String(info.getValue())}</span>,
    },
    {
      accessorKey: 'consequents',
      header: 'Consequent (THEN)',
      cell: (info) => <span style={{ color: mod.color }} className="font-semibold">{String(info.getValue())}</span>,
    },
    {
      accessorKey: 'support',
      header: 'Support',
      cell: (info) => <span className="font-mono-num">{Number(info.getValue()).toFixed(4)}</span>,
    },
    {
      accessorKey: 'confidence',
      header: 'Confidence',
      cell: (info) => <span className="font-mono-num">{(Number(info.getValue()) * 100).toFixed(1)}%</span>,
    },
    {
      accessorKey: 'lift',
      header: 'Lift',
      cell: (info) => <span className="font-mono-num font-semibold text-emerald-700 dark:text-emerald-300">{Number(info.getValue()).toFixed(2)}×</span>,
    },
  ];

  const splitLineColor = isDark ? '#1e293b' : '#e2e8f0';
  const labelColor = isDark ? '#cbd5e1' : '#000000';

  const bubbleOption = {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      formatter: (p: { data: [number, number, number, string, string] }) =>
        `<b>${p.data[3]} → ${p.data[4]}</b><br/>Support: ${p.data[0]}<br/>Confidence: ${(p.data[1] * 100).toFixed(1)}%<br/>Lift: ${p.data[2]}×`,
    },
    grid: { left: 55, right: 25, top: 25, bottom: 45 },
    xAxis: {
      name: 'Support',
      nameLocation: 'middle',
      nameGap: 28,
      nameTextStyle: { color: labelColor },
      axisLabel: { color: labelColor },
      type: 'value',
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    yAxis: {
      name: 'Confidence',
      nameTextStyle: { color: labelColor },
      axisLabel: { color: labelColor },
      type: 'value',
      min: 0.45,
      max: 1.02,
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    series: [
      {
        type: 'scatter',
        symbolSize: (d: number[]) => Math.max(8, Math.min(34, d[2] * 7)),
        itemStyle: { color: mod.color, opacity: 0.78 },
        data: filteredRules.map((r) => [r.support, r.confidence, r.lift, r.antecedents, r.consequents]),
      },
    ],
  };

  return (
    <div className="space-y-5">
      <div className="glass-card p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          {hasFpGrowth && (
            <div className="inline-flex rounded-lg border border-slate-300 dark:border-slate-700 p-0.5 bg-slate-100 dark:bg-slate-900/60">
              {(['apriori', 'fpgrowth'] as const).map((a) => (
                <button
                  key={a}
                  onClick={() => setAlgo(a)}
                  className={`px-3 py-1 text-xs font-semibold rounded-md transition-colors ${
                    algo === a
                      ? 'bg-white dark:bg-cyan-500/20 text-black dark:text-cyan-300 shadow-sm'
                      : 'text-slate-600 dark:text-slate-400 hover:text-black dark:hover:text-slate-200'
                  }`}
                >
                  {a === 'apriori' ? 'Apriori' : 'FP-Growth'}
                </button>
              ))}
            </div>
          )}
          <div className="text-xs text-slate-800 dark:text-slate-300">
            <span className="font-mono-num font-semibold">{activeSet.itemsetsCount}</span> frequent itemsets ·{' '}
            <span className="font-mono-num font-semibold">{activeSet.rulesCount}</span> total rules
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-5 text-xs">
          <label className="flex items-center gap-2 text-slate-800 dark:text-slate-300">
            <span>Min Confidence: <b className="font-mono-num">{(minConf * 100).toFixed(0)}%</b></span>
            <input
              type="range"
              min={0.5}
              max={0.95}
              step={0.05}
              value={minConf}
              onChange={(e) => setMinConf(parseFloat(e.target.value))}
              className="accent-cyan-600 dark:accent-cyan-400"
            />
          </label>
          <label className="flex items-center gap-2 text-slate-800 dark:text-slate-300">
            <span>Min Lift: <b className="font-mono-num">{minLift.toFixed(1)}×</b></span>
            <input
              type="range"
              min={1.0}
              max={3.5}
              step={0.2}
              value={minLift}
              onChange={(e) => setMinLift(parseFloat(e.target.value))}
              className="accent-cyan-600 dark:accent-cyan-400"
            />
          </label>
        </div>
      </div>

      <ChartCard
        key={`rule-bubble-${mod.id}-${algo}-${isDark}`}
        title={`Support vs. Confidence Bubble Chart (${algo.toUpperCase()})`}
        subtitle="Bubble size reflects Lift strength"
        option={bubbleOption}
        height={320}
      />

      <DataTable
        title={`Top Association Rules (${filteredRules.length} matching)`}
        data={filteredRules}
        columns={columns}
        exportFilename={`${mod.id}_${algo}_rules.csv`}
      />
    </div>
  );
}
