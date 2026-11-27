import { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { Play, Pause, Eye } from 'lucide-react';
import { modulesMap, findingsData, overviewData } from '../data';
import type { ChartAsset, ModuleId } from '../types/dw';
import { KpiCounter } from '../components/KpiCounter';
import { PipelineDiagram } from '../components/PipelineDiagram';
import { ChartCard } from '../components/ChartCard';
import { RuleExplorer } from '../components/RuleExplorer';
import { ShardGrid } from '../components/ShardGrid';
import { CaveatBanner } from '../components/CaveatBanner';
import { Lightbox } from '../components/Lightbox';
import { SourceTag } from '../components/SourceTag';
import { useIsDark } from '../hooks/useIsDark';

const TABS = [
  'Overview',
  'ETL & Schema',
  'OLAP & Findings',
  'Regression',
  'Association Rules',
  'Classification',
  'Benchmark',
  'Gallery',
] as const;

type TabName = (typeof TABS)[number];

export function ModulePage({ moduleId }: { moduleId: ModuleId }) {
  const isDark = useIsDark();
  const mod = modulesMap[moduleId];
  const [activeTab, setActiveTab] = useState<TabName>('Overview');
  const [lightboxAsset, setLightboxAsset] = useState<ChartAsset | null>(null);
  const [evoStep, setEvoStep] = useState(0);
  const [playingEvo, setPlayingEvo] = useState(false);

  useEffect(() => {
    setActiveTab('Overview');
    setEvoStep(0);
    setPlayingEvo(false);
  }, [moduleId]);

  useEffect(() => {
    if (!playingEvo) return;
    const t = setInterval(() => {
      setEvoStep((s) => {
        if (s >= mod.classification.evolution.length - 1) {
          setPlayingEvo(false);
          return s;
        }
        return s + 1;
      });
    }, 1200);
    return () => clearInterval(t);
  }, [playingEvo, mod.classification.evolution.length]);

  const labelColor = isDark ? '#cbd5e1' : '#000000';
  const splitLineColor = isDark ? '#1e293b' : '#e2e8f0';

  const scatterOption = {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'item' },
    grid: { left: 60, right: 20, top: 25, bottom: 45 },
    xAxis: {
      name: 'Actual Payment ($)',
      nameLocation: 'middle',
      nameGap: 28,
      nameTextStyle: { color: labelColor },
      axisLabel: { color: labelColor },
      type: 'value',
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    yAxis: {
      name: 'Predicted ($)',
      nameTextStyle: { color: labelColor },
      axisLabel: { color: labelColor },
      type: 'value',
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    series: [
      {
        name: 'Multiple Linear',
        type: 'scatter',
        symbolSize: 5,
        itemStyle: { color: mod.color, opacity: 0.65 },
        data: mod.regression.scatterSample.map((p) => [p.actual, p.multiplePred]),
      },
      {
        name: 'Simple Linear',
        type: 'scatter',
        symbolSize: 4,
        itemStyle: { color: '#64748b', opacity: 0.35 },
        data: mod.regression.scatterSample.map((p) => [p.actual, p.simplePred]),
      },
    ],
  };

  const residOption = {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'item' },
    grid: { left: 60, right: 20, top: 25, bottom: 45 },
    xAxis: {
      name: 'Predicted Payment ($)',
      nameLocation: 'middle',
      nameGap: 28,
      nameTextStyle: { color: labelColor },
      axisLabel: { color: labelColor },
      type: 'value',
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    yAxis: {
      name: 'Residual ($)',
      nameTextStyle: { color: labelColor },
      axisLabel: { color: labelColor },
      type: 'value',
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    series: [
      {
        name: 'Multiple Residual',
        type: 'scatter',
        symbolSize: 5,
        itemStyle: { color: mod.color, opacity: 0.65 },
        data: mod.regression.scatterSample.map((p) => [p.multiplePred, p.multipleResid]),
      },
    ],
  };

  const featImpOption = {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    grid: { left: 190, right: 25, top: 15, bottom: 30 },
    xAxis: {
      type: 'value',
      axisLabel: { color: labelColor },
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    yAxis: {
      type: 'category',
      inverse: true,
      data: mod.classification.featureImportance.slice(0, 12).map((f) => f.feature),
      axisLabel: { fontSize: 10, color: labelColor },
    },
    series: [
      {
        type: 'bar',
        itemStyle: { color: mod.color, borderRadius: [0, 4, 4, 0] },
        data: mod.classification.featureImportance.slice(0, 12).map((f) => f.importance),
      },
    ],
  };

  const benchOption = {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis' },
    legend: { top: 0, textStyle: { color: labelColor } },
    grid: { left: 55, right: 20, top: 40, bottom: 35 },
    xAxis: {
      type: 'category',
      data: mod.benchmark.queries.map((q) => q.name),
      axisLabel: { color: labelColor },
    },
    yAxis: {
      name: 'Latency (ms)',
      nameTextStyle: { color: labelColor },
      axisLabel: { color: labelColor },
      type: 'value',
      splitLine: { lineStyle: { color: splitLineColor } },
    },
    series: [
      { name: 'Min ms', type: 'bar', data: mod.benchmark.queries.map((q) => q.min), itemStyle: { color: '#64748b' } },
      { name: 'Avg ms', type: 'bar', data: mod.benchmark.queries.map((q) => q.avg), itemStyle: { color: mod.color } },
      { name: 'Max ms', type: 'bar', data: mod.benchmark.queries.map((q) => q.max), itemStyle: { color: '#e11d48' } },
    ],
  };

  return (
    <motion.div
      key={moduleId}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="space-y-6"
    >
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider mb-1" style={{ color: mod.color }}>
            <span className="h-2 w-2 rounded-full" style={{ backgroundColor: mod.color }} />
            <span>{mod.id.toUpperCase()} ARCHITECTURE</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-black dark:text-white">{mod.name}</h1>
          <p className="text-sm text-slate-700 dark:text-slate-400 mt-1">{mod.tagline}</p>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {mod.stack.map((tech) => (
            <span
              key={tech}
              className="px-2.5 py-1 rounded-lg text-xs font-medium border border-slate-300 dark:border-slate-700/70 bg-slate-100 dark:bg-slate-900/60 text-black dark:text-slate-200"
            >
              {tech}
            </span>
          ))}
        </div>
      </div>

      {/* 8 Standardized Tabs */}
      <div className="flex overflow-x-auto gap-1.5 pb-1 border-b border-slate-200 dark:border-slate-800/80 no-print" role="tablist">
        {TABS.map((tab) => (
          <button
            key={tab}
            role="tab"
            aria-selected={activeTab === tab}
            onClick={() => setActiveTab(tab)}
            className={`px-3.5 py-2 rounded-t-xl text-xs sm:text-sm font-semibold whitespace-nowrap transition-colors ${
              activeTab === tab
                ? 'bg-slate-100 dark:bg-slate-800/90 text-black dark:text-white border-b-2'
                : 'text-slate-600 dark:text-slate-400 hover:text-black dark:hover:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-900/40'
            }`}
            style={activeTab === tab ? { borderBottomColor: mod.color } : undefined}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {activeTab === 'Overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {mod.kpis.map((k) => (
              <KpiCounter key={k.label} {...k} accentColor={mod.color} />
            ))}
          </div>
          <PipelineDiagram moduleId={moduleId} />
          <div className="glass-card p-5 grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div>
              <div className="text-xs text-slate-600 dark:text-slate-400">Database / Engine</div>
              <div className="font-semibold text-black dark:text-slate-100 mt-0.5">{mod.datasetSlice.database}</div>
            </div>
            <div>
              <div className="text-xs text-slate-600 dark:text-slate-400">Evaluation Split</div>
              <div className="font-semibold text-black dark:text-slate-100 mt-0.5">{mod.datasetSlice.splitMethod}</div>
            </div>
            <div>
              <div className="text-xs text-slate-600 dark:text-slate-400">Train / Test Rows</div>
              <div className="font-mono-num font-semibold text-black dark:text-slate-100 mt-0.5">
                {mod.datasetSlice.trainRows.toLocaleString()} / {mod.datasetSlice.testRows.toLocaleString()}
              </div>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'ETL & Schema' && (
        <div className="space-y-5">
          <div className="glass-card p-5 space-y-3">
            <h3 className="text-base font-bold text-black dark:text-white">Star Schema &amp; Curation Pipeline</h3>
            <p className="text-sm text-slate-800 dark:text-slate-300">
              Raw CMS Medicare Inpatient files (2022–2024) were profiled, audited, and curated into 100,000 validated rows
              with derived analytical bands (<code className="font-mono text-xs bg-slate-100 dark:bg-slate-800 px-1 py-0.5 rounded">PaymentBand</code>,{' '}
              <code className="font-mono text-xs bg-slate-100 dark:bg-slate-800 px-1 py-0.5 rounded">ChargeBand</code>,{' '}
              <code className="font-mono text-xs bg-slate-100 dark:bg-slate-800 px-1 py-0.5 rounded">DischargeVolumeBand</code>,{' '}
              <code className="font-mono text-xs bg-slate-100 dark:bg-slate-800 px-1 py-0.5 rounded">ProviderVolumeBand</code>,{' '}
              <code className="font-mono text-xs bg-slate-100 dark:bg-slate-800 px-1 py-0.5 rounded">HighPaymentFlag</code>).
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/60 p-4">
                <div className="text-xs font-semibold uppercase tracking-wider mb-2" style={{ color: mod.color }}>
                  Fact Table: {overviewData.starSchema.factTable.name}
                </div>
                <div className="text-xs text-black dark:text-slate-300 space-y-1 font-mono">
                  {overviewData.starSchema.factTable.measures.map((m) => (
                    <div key={m}>• {m}</div>
                  ))}
                </div>
              </div>
              <div className="rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/60 p-4">
                <div className="text-xs font-semibold uppercase tracking-wider mb-2" style={{ color: mod.color }}>
                  Dimension Tables (4)
                </div>
                <div className="text-xs text-black dark:text-slate-300 space-y-1.5">
                  {overviewData.starSchema.dimensions.map((d) => (
                    <div key={d.name}>
                      <span className="font-mono font-semibold text-black dark:text-slate-100">{d.name}</span>{' '}
                      <span className="text-slate-600 dark:text-slate-400">({d.attributes.join(', ')})</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'OLAP & Findings' && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {findingsData.slice(0, 4).map((f) => (
              <div key={f.id} className="glass-card p-4 space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <h4 className="text-sm font-bold text-black dark:text-white">{f.title}</h4>
                  <SourceTag source={f.source} />
                </div>
                <p className="text-xs text-slate-800 dark:text-slate-300">{f.interpretation}</p>
              </div>
            ))}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {mod.charts
              .filter((c) => c.caption.includes('OLAP') || c.caption.includes('Power BI') || c.caption.includes('EDA'))
              .map((c) => (
                <button
                  key={c.url}
                  onClick={() => setLightboxAsset(c)}
                  className="glass-card p-3 text-left hover:border-slate-400 dark:hover:border-slate-600 transition-colors group"
                >
                  <div className="aspect-video rounded-lg overflow-hidden bg-white border border-slate-200 dark:border-transparent mb-2">
                    <img src={c.url} alt={c.caption} loading="lazy" className="w-full h-full object-contain" />
                  </div>
                  <div className="text-xs font-medium text-black dark:text-slate-200 truncate">{c.caption}</div>
                </button>
              ))}
          </div>
        </div>
      )}

      {activeTab === 'Regression' && (
        <div className="space-y-6">
          <CaveatBanner title="Regression Context" items={[mod.regression.notes]} />
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {mod.regression.models.map((m) => (
              <div key={m.name} className="glass-card p-4 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <div className="text-sm font-bold text-black dark:text-white">{m.name}</div>
                  <SourceTag source={m.source} />
                </div>
                <div className="grid grid-cols-3 gap-2 pt-1">
                  <div className="rounded-lg bg-slate-100 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 px-2 py-1.5 min-w-0">
                    <div className="text-[11px] text-slate-600 dark:text-slate-400">R²</div>
                    <div className="font-mono-num text-xs sm:text-[13px] font-bold" style={{ color: mod.color }}>{m.r2.toFixed(4)}</div>
                  </div>
                  <div className="rounded-lg bg-slate-100 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 px-2 py-1.5 min-w-0">
                    <div className="text-[11px] text-slate-600 dark:text-slate-400">RMSE ($)</div>
                    <div className="font-mono-num text-xs sm:text-[13px] font-semibold text-black dark:text-slate-100">
                      {m.rmse.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-100 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 px-2 py-1.5 min-w-0">
                    <div className="text-[11px] text-slate-600 dark:text-slate-400">MAE ($)</div>
                    <div className="font-mono-num text-xs sm:text-[13px] font-semibold text-black dark:text-slate-100">
                      {m.mae.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </div>
                  </div>
                </div>
                <p className="text-xs text-slate-700 dark:text-slate-400">{m.notes}</p>
              </div>
            ))}
          </div>

          {mod.regression.seenVsUnseenDrg && (
            <div className="glass-card p-5 border border-amber-400/60 dark:border-amber-500/40 bg-amber-50/70 dark:bg-amber-500/5">
              <h3 className="text-sm font-bold text-amber-900 dark:text-amber-300 mb-2">Seen vs. Unseen DRG Validation (2024 Holdout)</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="p-3 rounded-xl bg-white dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800">
                  <div className="text-xs text-slate-600 dark:text-slate-400">Seen DRGs ({mod.regression.seenVsUnseenDrg.seenRecords.toLocaleString()} records)</div>
                  <div className="text-2xl font-bold font-mono-num text-emerald-700 dark:text-emerald-400">${mod.regression.seenVsUnseenDrg.seenMae.toLocaleString()} MAE</div>
                </div>
                <div className="p-3 rounded-xl bg-white dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800">
                  <div className="text-xs text-slate-600 dark:text-slate-400">Unseen DRGs ({mod.regression.seenVsUnseenDrg.unseenDrgCount} new DRGs, {mod.regression.seenVsUnseenDrg.unseenRecords} records)</div>
                  <div className="text-2xl font-bold font-mono-num text-rose-700 dark:text-rose-400">${mod.regression.seenVsUnseenDrg.unseenMae.toLocaleString()} MAE</div>
                </div>
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <ChartCard key={`scatter-${moduleId}-${activeTab}-${isDark}`} title="Actual vs. Predicted Payment (500-Point Sample)" option={scatterOption} />
            <ChartCard key={`resid-${moduleId}-${activeTab}-${isDark}`} title="Residual Plot (Multiple Linear Regression)" option={residOption} />
          </div>
        </div>
      )}

      {activeTab === 'Association Rules' && <RuleExplorer mod={mod} />}

      {activeTab === 'Classification' && (
        <div className="space-y-6">
          {/* Model Evolution Stepper */}
          <div className="glass-card p-5">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-sm font-bold text-black dark:text-white">Model Evolution Stepper</h3>
                <p className="text-xs text-slate-600 dark:text-slate-400">Target: {mod.classification.target}</p>
              </div>
              {mod.classification.evolution.length > 1 && (
                <button
                  onClick={() => {
                    setEvoStep(0);
                    setPlayingEvo((p) => !p);
                  }}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-black dark:text-slate-100"
                >
                  {playingEvo ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                  {playingEvo ? 'Pause' : 'Play Evolution'}
                </button>
              )}
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {mod.classification.evolution.map((st, idx) => (
                <button
                  key={st.stage}
                  onClick={() => setEvoStep(idx)}
                  className={`p-3.5 rounded-xl border text-left transition-all ${
                    evoStep === idx
                      ? 'bg-slate-100 dark:bg-slate-800/80 border-cyan-600 dark:border-cyan-400/60 scale-[1.01]'
                      : 'bg-slate-50 dark:bg-slate-900/40 border-slate-200 dark:border-slate-800'
                  }`}
                >
                  <div className="text-xs text-slate-600 dark:text-slate-400">{st.stage}</div>
                  <div className="text-xl font-bold font-mono-num mt-1" style={{ color: mod.color }}>
                    {(st.accuracy * 100).toFixed(2)}%
                  </div>
                  <div className="text-xs text-slate-600 dark:text-slate-400 font-mono-num">Weighted F1: {st.f1.toFixed(4)}</div>
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <ChartCard
              key={`feat-${moduleId}-${activeTab}-${isDark}`}
              title="Top 12 Feature Importances"
              option={featImpOption}
              height={360}
              source={mod.classification.source}
            />
            <div className="glass-card p-5 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-black dark:text-white">Classification Summary</h3>
                <SourceTag source={mod.classification.source} />
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
                <div className="p-3 rounded-xl bg-slate-100 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800">
                  <div className="text-slate-600 dark:text-slate-400">Test Accuracy</div>
                  <div className="text-lg font-bold font-mono-num text-black dark:text-white">{(mod.classification.metrics.testAccuracy * 100).toFixed(2)}%</div>
                </div>
                <div className="p-3 rounded-xl bg-slate-100 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800">
                  <div className="text-slate-600 dark:text-slate-400">Weighted F1</div>
                  <div className="text-lg font-bold font-mono-num text-black dark:text-white">{mod.classification.metrics.weightedF1.toFixed(4)}</div>
                </div>
                <div className="p-3 rounded-xl bg-slate-100 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800">
                  <div className="text-slate-600 dark:text-slate-400">Macro ROC-AUC</div>
                  <div className="text-lg font-bold font-mono-num" style={{ color: mod.color }}>{mod.classification.metrics.macroRocAuc.toFixed(4)}</div>
                </div>
              </div>
              {mod.classification.perClass.length > 0 && (
                <table className="w-full text-xs text-left">
                  <thead className="text-black dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
                    <tr>
                      <th className="py-2">Band</th>
                      <th>Precision</th>
                      <th>Recall</th>
                      <th>F1</th>
                      <th>Support</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200 dark:divide-slate-800/60 font-mono-num text-black dark:text-slate-200">
                    {mod.classification.perClass.map((c) => (
                      <tr key={c.band}>
                        <td className="py-2 font-sans font-semibold text-black dark:text-slate-200">{c.band}</td>
                        <td>{c.precision.toFixed(2)}</td>
                        <td>{c.recall.toFixed(2)}</td>
                        <td>{c.f1.toFixed(2)}</td>
                        <td>{c.support.toLocaleString()}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'Benchmark' && (
        <div className="space-y-6">
          <CaveatBanner
            title={mod.benchmark.available ? 'Benchmark Methodology & Caveats' : 'Not Part of This Module'}
            items={[mod.benchmark.method, ...mod.benchmark.caveats]}
          />
          {mod.benchmark.storageMB && (
            <div className="glass-card p-4 inline-flex items-center gap-3">
              <span className="text-sm text-slate-700 dark:text-slate-300">Database Storage:</span>
              <span className="font-mono-num font-bold text-black dark:text-white">{mod.benchmark.storageMB} MB</span>
              <SourceTag source={mod.benchmark.source} />
            </div>
          )}
          {mod.benchmark.available && (
            <>
              <ChartCard
                key={`bench-${moduleId}-${activeTab}-${isDark}`}
                title="5-Run Query Latency (Min / Avg / Max ms)"
                subtitle={mod.benchmark.hardware}
                option={benchOption}
                source={mod.benchmark.source}
              />
              {mod.benchmark.shards && <ShardGrid shards={mod.benchmark.shards} />}
            </>
          )}
          {!mod.benchmark.available && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {mod.charts
                .filter((c) => c.caption.includes('Streaming'))
                .map((c) => (
                  <button
                    key={c.url}
                    onClick={() => setLightboxAsset(c)}
                    className="glass-card p-3 text-left hover:border-slate-400 dark:hover:border-slate-600 transition-colors"
                  >
                    <div className="aspect-video rounded-lg overflow-hidden bg-white border border-slate-200 dark:border-transparent mb-2">
                      <img src={c.url} alt={c.caption} loading="lazy" className="w-full h-full object-contain" />
                    </div>
                    <div className="text-xs font-medium text-black dark:text-slate-200">{c.caption}</div>
                  </button>
                ))}
            </div>
          )}
        </div>
      )}

      {activeTab === 'Gallery' && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {mod.charts.map((c) => (
            <button
              key={c.url}
              onClick={() => setLightboxAsset(c)}
              className="glass-card p-3 text-left hover:border-slate-400 dark:hover:border-slate-500 transition-all group"
            >
              <div className="relative aspect-video rounded-lg overflow-hidden bg-white border border-slate-200 dark:border-transparent mb-2.5">
                <img src={c.url} alt={c.caption} loading="lazy" className="w-full h-full object-contain" />
                <div className="absolute inset-0 bg-black/40 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                  <Eye className="h-6 w-6 text-white" />
                </div>
              </div>
              <div className="text-xs font-semibold text-black dark:text-slate-100 truncate">{c.caption}</div>
              <div className="mt-1"><SourceTag source={c.source} /></div>
            </button>
          ))}
        </div>
      )}

      <Lightbox asset={lightboxAsset} onClose={() => setLightboxAsset(null)} />
    </motion.div>
  );
}
