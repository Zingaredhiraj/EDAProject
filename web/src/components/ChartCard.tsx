import { useRef, useState } from 'react';
import ReactECharts from 'echarts-for-react';
import { Download, Maximize2, X } from 'lucide-react';
import { SourceTag } from './SourceTag';
import { useIsDark } from '../hooks/useIsDark';

interface ChartCardProps {
  title: string;
  subtitle?: string;
  option: Record<string, unknown>;
  height?: number;
  source?: string;
}

export function ChartCard({ title, subtitle, option, height = 340, source }: ChartCardProps) {
  const chartRef = useRef<ReactECharts>(null);
  const [expanded, setExpanded] = useState(false);
  const isDark = useIsDark();

  const themedOption = {
    textStyle: { color: isDark ? '#e2e8f0' : '#000000' },
    ...option,
  };

  const handleDownload = () => {
    const inst = chartRef.current?.getEchartsInstance();
    if (!inst) return;
    const url = inst.getDataURL({
      type: 'png',
      pixelRatio: 2,
      backgroundColor: isDark ? '#0d1526' : '#ffffff',
    });
    const a = document.createElement('a');
    a.href = url;
    a.download = `${title.toLowerCase().replace(/[^a-z0-9]+/g, '_')}.png`;
    a.click();
  };

  return (
    <>
      <div className="glass-card p-4 sm:p-5 flex flex-col gap-3">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h3 className="text-sm sm:text-base font-bold text-black dark:text-slate-100">{title}</h3>
            {subtitle && <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">{subtitle}</p>}
          </div>
          <div className="flex items-center gap-1.5 shrink-0 no-print">
            {source && <SourceTag source={source} />}
            <button
              onClick={handleDownload}
              title="Download PNG"
              className="p-1.5 rounded-lg border border-slate-300 dark:border-slate-700/60 hover:bg-slate-100 dark:hover:bg-slate-800 text-black dark:text-slate-300 transition-colors"
            >
              <Download className="h-3.5 w-3.5" />
            </button>
            <button
              onClick={() => setExpanded(true)}
              title="Expand chart"
              className="p-1.5 rounded-lg border border-slate-300 dark:border-slate-700/60 hover:bg-slate-100 dark:hover:bg-slate-800 text-black dark:text-slate-300 transition-colors"
            >
              <Maximize2 className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
        <div style={{ height }}>
          <ReactECharts
            ref={chartRef}
            option={themedOption}
            notMerge={true}
            style={{ height: '100%', width: '100%' }}
            theme={isDark ? 'dark' : undefined}
            opts={{ renderer: 'canvas' }}
          />
        </div>
      </div>

      {expanded && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4"
          onClick={() => setExpanded(false)}
        >
          <div
            className="glass-card w-full max-w-6xl p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between mb-4">
              <div>
                <h3 className="text-lg font-bold text-black dark:text-slate-100">{title}</h3>
                {subtitle && <p className="text-xs text-slate-600 dark:text-slate-400">{subtitle}</p>}
              </div>
              <button
                onClick={() => setExpanded(false)}
                className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-black dark:text-slate-300"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div style={{ height: 520 }}>
              <ReactECharts
                option={themedOption}
                notMerge={true}
                style={{ height: '100%', width: '100%' }}
                theme={isDark ? 'dark' : undefined}
              />
            </div>
          </div>
        </div>
      )}
    </>
  );
}
