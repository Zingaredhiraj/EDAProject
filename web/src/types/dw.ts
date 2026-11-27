export type ModuleId = 'batch' | 'distributed' | 'realtime';

export interface KpiItem {
  label: string;
  value: string;
  unit: string;
  source: string;
}

export interface RegressionModel {
  name: string;
  mae: number;
  mse: number;
  rmse: number;
  r2: number;
  notes: string;
  source: string;
}

export interface ScatterPoint {
  actual: number;
  simplePred: number;
  multiplePred: number;
  simpleResid: number;
  multipleResid: number;
}

export interface AssociationRule {
  antecedents: string;
  consequents: string;
  support: number;
  confidence: number;
  lift: number;
  leverage: number;
  source: string;
}

export interface QueryBenchmark {
  name: string;
  runs: number;
  avg: number;
  min: number;
  max: number;
  std: number;
  source: string;
}

export interface ChartAsset {
  name: string;
  url: string;
  caption: string;
  source: string;
  module: string;
}

export interface DWModule {
  id: ModuleId;
  name: string;
  tagline: string;
  color: string;
  stack: string[];
  datasetSlice: {
    totalRows: number;
    trainRows: number;
    testRows: number;
    years: string;
    splitMethod: string;
    database: string;
  };
  kpis: KpiItem[];
  regression: {
    models: RegressionModel[];
    coefficients: { feature: string; coefficient: number; source: string }[];
    vif: { feature: string; vif: number; source: string }[];
    residualStats: {
      mean: number;
      std: number;
      skewness: number;
      min: number;
      max: number;
      outliersAbove3SD: number;
      source: string;
    } | null;
    scatterSample: ScatterPoint[];
    seenVsUnseenDrg?: {
      trainDrgCount: number;
      testDrgCount: number;
      unseenDrgCount: number;
      seenRecords: number;
      seenMae: number;
      unseenRecords: number;
      unseenMae: number;
      source: string;
    };
    notes: string;
  };
  rules: {
    algorithms: string[];
    params: { minSupport: number; minConfidence: number; minLift: number };
    apriori: {
      itemsetsCount: number;
      rulesCount: number;
      rules: AssociationRule[];
    };
    fpgrowth?: {
      itemsetsCount: number;
      rulesCount: number;
      rules: AssociationRule[];
    };
  };
  classification: {
    target: string;
    evolution: { stage: string; accuracy: number; f1: number }[];
    metrics: {
      trainAccuracy: number | null;
      testAccuracy: number;
      balancedAccuracy: number | null;
      weightedPrecision: number;
      weightedRecall: number;
      weightedF1: number;
      macroF1: number;
      macroRocAuc: number;
      weightedRocAuc: number;
      treeDepth?: number;
      leaves?: number;
      features?: number;
    };
    rocByClass: { band: string; auc: number }[];
    perClass: { band: string; precision: number; recall: number; f1: number; support: number }[];
    featureImportance: { feature: string; importance: number }[];
    source: string;
  };
  benchmark: {
    available: boolean;
    hardware: string;
    method: string;
    storageMB: number | null;
    queries: QueryBenchmark[];
    shards: { worker: string; factShards: number; summaryShards: number }[] | null;
    caveats: string[];
    source: string;
  };
  charts: ChartAsset[];
}

export interface AnalyticalFinding {
  id: string;
  title: string;
  businessQuestion: string;
  interpretation: string;
  recommendation: string;
  table: { headers: string[]; rows: string[][] };
  source: string;
}

export interface ManifestEntry {
  path: string;
  name: string;
  ext: string;
  sizeBytes: number;
  sha256: string;
  module: string;
}
