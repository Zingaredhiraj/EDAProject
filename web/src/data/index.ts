import batchJson from './batch.json';
import distributedJson from './distributed.json';
import realtimeJson from './realtime.json';
import overviewJson from './overview.json';
import findingsJson from './findings.json';
import manifestJson from './manifest.json';
import walkthroughJson from './walkthrough.json';
import type { AnalyticalFinding, DWModule, ManifestEntry, ModuleId } from '../types/dw';

export const modulesMap: Record<ModuleId, DWModule> = {
  batch: batchJson as DWModule,
  distributed: distributedJson as DWModule,
  realtime: realtimeJson as DWModule,
};

export const allModules: DWModule[] = [
  modulesMap.batch,
  modulesMap.distributed,
  modulesMap.realtime,
];

export const overviewData = overviewJson;
export const findingsData = findingsJson as AnalyticalFinding[];
export const manifestData = manifestJson as ManifestEntry[];
export const walkthroughData = walkthroughJson as {
  step: number;
  title: string;
  route: string;
  summary: string;
}[];
