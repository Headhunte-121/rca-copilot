export const CATEGORY_LABELS: Record<string, string> = {
  PROCESS_PARAMETER_EXCURSION: 'Process-parameter excursion',
  OOS_OOT_RESULT: 'OOS / OOT result',
  EQUIPMENT_FAILURE: 'Equipment failure',
  UTILITY_FAILURE: 'Utility failure',
  CONTAMINATION: 'Contamination / particulates',
  RAW_MATERIAL: 'Raw material / solvent',
  DOCUMENTATION_DATA_INTEGRITY: 'Documentation / data integrity',
  ENVIRONMENTAL: 'Environmental / HVAC',
  PERSONNEL_PROCEDURAL: 'Personnel / procedural',
  PACKAGING_LABELLING: 'Packaging / labelling',
  OTHER: 'Other',
};

export const DEPT_LABELS: Record<string, string> = {
  QA: 'QA',
  QC_ANALYTICAL: 'QC Analytical',
  PRODUCTION: 'Production',
  MAINTENANCE_ENGINEERING: 'Maintenance Engineering',
  UTILITIES: 'Utilities',
  REGULATORY_AFFAIRS: 'Regulatory Affairs',
  SUPPLY_CHAIN: 'Supply Chain',
};

export const M_ORDER = ['MACHINE', 'METHOD', 'MATERIAL', 'MEASUREMENT', 'MAN', 'MILIEU'] as const;
export type MKey = (typeof M_ORDER)[number];
export const M_LABELS: Record<string, string> = {
  MACHINE: 'Machine',
  METHOD: 'Method',
  MATERIAL: 'Material',
  MEASUREMENT: 'Measurement',
  MAN: 'Man',
  MILIEU: 'Milieu (Environment)',
};

export const DISPOSITION_LABELS: Record<string, string> = {
  HOLD: 'Hold',
  REPROCESS: 'Reprocess',
  REWORK: 'Rework',
  REJECT: 'Reject',
  USE_WITH_JUSTIFICATION: 'Use with justification',
};

export const UNITS = ['kg', 'g', 'L', 'drums', 'batches'] as const;

export const EQUIPMENT_TAG = /^(GLR|SSR|R|ANFD|RCVD|CF|FBD)-\d+[A-Z]?$/;

export function formatDate(iso?: string | null): string {
  if (!iso) return '';
  const d = new Date(`${iso.slice(0, 10)}T00:00:00Z`);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric', timeZone: 'UTC' });
}

export function formatUtcTime(iso?: string | null): string {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return `${d.toISOString().slice(11, 19)} UTC`;
}

export function pathLabel(path: string, form?: any): string {
  const why = /s3\.five_whys\[(\w+)\]/.exec(path);
  if (why && form) {
    const step = form.s3.five_whys.find((w: any) => w.id === why[1]);
    if (step) return `Why ${step.level}`;
  }
  if (path.startsWith('s4.primary_root_cause')) return 'Root cause';
  if (path.startsWith('s4.mechanistic')) return 'Rationale';
  if (path.startsWith('s5.capa')) return 'CAPA action';
  if (path.startsWith('s4.evidence_gaps')) return 'Evidence gap';
  if (path.startsWith('s3.fishbone.')) return `${M_LABELS[path.split('.')[2]] ?? 'Fishbone'} branch`;
  return path;
}
