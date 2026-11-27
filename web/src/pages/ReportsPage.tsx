import type { ColumnDef } from '@tanstack/react-table';
import { Download, FileText } from 'lucide-react';
import { manifestData, overviewData } from '../data';
import type { ManifestEntry } from '../types/dw';
import { DataTable } from '../components/DataTable';

export function ReportsPage() {
  const columns: ColumnDef<ManifestEntry, unknown>[] = [
    {
      accessorKey: 'name',
      header: 'File Name',
      cell: (i) => (
        <span
          className="font-medium text-black dark:text-slate-100 truncate max-w-[200px] block"
          title={String(i.getValue())}
        >
          {String(i.getValue())}
        </span>
      ),
    },
    {
      accessorKey: 'module',
      header: 'Module',
      cell: (i) => <span className="uppercase text-[11px] font-semibold px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-800 text-black dark:text-slate-200">{String(i.getValue())}</span>,
    },
    {
      accessorKey: 'ext',
      header: 'Type',
      cell: (i) => <span className="font-mono text-xs text-cyan-800 dark:text-cyan-300">.{String(i.getValue())}</span>,
    },
    {
      accessorKey: 'sizeBytes',
      header: 'Size',
      cell: (i) => <span className="font-mono-num text-xs">{(Number(i.getValue()) / 1024).toFixed(1)} KB</span>,
    },
    {
      accessorKey: 'path',
      header: 'Source Path',
      cell: (i) => (
        <span
          className="font-mono text-[11px] text-slate-600 dark:text-slate-400 truncate max-w-[160px] sm:max-w-[200px] block"
          title={String(i.getValue())}
        >
          {String(i.getValue())}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-black dark:text-white">Reports &amp; 100% File Index</h1>
        <p className="text-sm text-slate-700 dark:text-slate-400 mt-1">
          Downloadable PDF/DOCX/Power BI deliverables plus the complete SHA-256 verified manifest of all {manifestData.length} project files.
        </p>
      </div>

      {/* Downloadable Reports */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {overviewData.reports.map((r) => (
          <a
            key={r.url}
            href={r.url}
            download={r.name}
            className="glass-card p-4 flex items-center justify-between gap-3 hover:border-cyan-600 dark:hover:border-cyan-500/50 transition-colors"
          >
            <div className="flex items-center gap-3 min-w-0">
              <FileText className="h-5 w-5 text-cyan-700 dark:text-cyan-400 shrink-0" />
              <div className="min-w-0">
                <div className="text-xs font-semibold text-black dark:text-white truncate">{r.name}</div>
                <div className="text-[11px] text-slate-600 dark:text-slate-400 uppercase">{r.module} · .{r.ext} · {(r.sizeBytes / 1024).toFixed(0)} KB</div>
              </div>
            </div>
            <Download className="h-4 w-4 text-slate-600 dark:text-slate-400 shrink-0" />
          </a>
        ))}
      </div>

      {/* Complete manifest */}
      <DataTable
        title="Complete Source File Inventory"
        data={manifestData}
        columns={columns}
        exportFilename="edaproject_file_manifest.csv"
        pageSize={15}
      />
    </div>
  );
}
