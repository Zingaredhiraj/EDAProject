import { useEffect, useState } from 'react';
import { useReducedMotion } from 'framer-motion';
import { SourceTag } from './SourceTag';

interface KpiCounterProps {
  label: string;
  value: string;
  unit?: string;
  source?: string;
  accentColor?: string;
}

export function KpiCounter({ label, value, unit, source, accentColor }: KpiCounterProps) {
  const prefersReduced = useReducedMotion();
  const [display, setDisplay] = useState(value);

  useEffect(() => {
    if (prefersReduced) {
      setDisplay(value);
      return;
    }
    const match = value.match(/^([^0-9.-]*)([0-9,.]+)(.*)$/);
    if (!match) {
      setDisplay(value);
      return;
    }
    const [, prefix, numStr, suffix] = match;
    const target = parseFloat(numStr.replace(/,/g, ''));
    if (isNaN(target)) {
      setDisplay(value);
      return;
    }
    const decimals = numStr.includes('.') ? numStr.split('.')[1].length : 0;
    const hasCommas = numStr.includes(',');
    const duration = 750;
    const start = performance.now();

    let raf = 0;
    const tick = (now: number) => {
      const t = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      const current = target * eased;
      const formatted = current.toLocaleString('en-US', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
        useGrouping: hasCommas,
      });
      setDisplay(`${prefix}${formatted}${suffix}`);
      if (t < 1) raf = requestAnimationFrame(tick);
      else setDisplay(value);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [value, prefersReduced]);

  return (
    <div className="glass-card p-4 flex flex-col justify-between gap-2 transition-transform hover:-translate-y-0.5">
      <div className="flex items-start justify-between gap-1 flex-wrap">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-700 dark:text-slate-400 leading-tight">
          {label}
        </span>
        {source && <SourceTag source={source} />}
      </div>
      <div className="flex items-baseline gap-1.5 flex-wrap">
        <span
          className="text-xl sm:text-2xl font-bold font-mono-num tracking-tight break-all text-black dark:text-white"
          style={accentColor ? { color: accentColor } : undefined}
        >
          {display}
        </span>
        {unit && <span className="text-xs text-slate-600 dark:text-slate-400 font-medium shrink-0">{unit}</span>}
      </div>
    </div>
  );
}
