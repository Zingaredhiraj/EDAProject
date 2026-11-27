import { X } from 'lucide-react';
import type { ChartAsset } from '../types/dw';
import { SourceTag } from './SourceTag';

interface LightboxProps {
  asset: ChartAsset | null;
  onClose: () => void;
}

export function Lightbox({ asset, onClose }: LightboxProps) {
  if (!asset) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 backdrop-blur-sm p-4"
      onClick={onClose}
    >
      <div
        className="glass-card max-w-5xl w-full p-4 sm:p-6 flex flex-col gap-3"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 flex-wrap">
            <h3 className="text-base font-bold text-black dark:text-slate-100">{asset.caption}</h3>
            <SourceTag source={asset.source} />
          </div>
          <button
            onClick={onClose}
            aria-label="Close lightbox"
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-black dark:text-slate-300"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        <div className="overflow-auto max-h-[75vh] rounded-xl bg-white p-2 flex items-center justify-center">
          <img
            src={asset.url}
            alt={asset.caption}
            className="max-w-full max-h-[70vh] object-contain"
          />
        </div>
      </div>
    </div>
  );
}
