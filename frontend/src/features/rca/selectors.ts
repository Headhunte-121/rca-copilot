import { createSelector } from '@reduxjs/toolkit';
import type { RootState } from '../../app/store';
import type { GateFailure, RCAFormState } from '../../api/types';

export const selectForm = (s: RootState) => s.rca.form;
export const selectS1 = (s: RootState) => s.rca.form?.s1;
export const selectS2 = (s: RootState) => s.rca.form?.s2;
export const selectS3 = (s: RootState) => s.rca.form?.s3;
export const selectS4 = (s: RootState) => s.rca.form?.s4;
export const selectS5 = (s: RootState) => s.rca.form?.s5;
export const selectMeta = (s: RootState) => s.rca.form?.meta ?? {};
export const selectStale = (s: RootState) => s.rca.form?.stale ?? [];
export const selectPulses = (s: RootState) => s.rca.pulses;
export const selectIsCommitted = (s: RootState) => s.rca.form?.record.status === 'COMMITTED';

const G1: Array<[string, string]> = [
  ['s1.deviation_ref', 'Deviation Ref #'],
  ['s1.occurrence_date', 'Date of occurrence'],
  ['s1.api_name', 'API molecule'],
  ['s1.batch_number', 'Batch number'],
  ['s1.manufacturing_stage', 'Stage / unit operation'],
  ['s1.equipment_ids', 'Equipment tags'],
  ['s2.deviation_category', 'Deviation category'],
  ['s2.severity', 'Severity'],
  ['s2.incident_summary', 'Incident summary'],
  ['s2.immediate_containment', 'Immediate containment'],
  ['s4.primary_root_cause', 'Primary root cause'],
];

/** Readiness checklist for the UI only. The server re-computes every gate at commit. */
export function computeReadiness(form: RCAFormState): GateFailure[] {
  const out: GateFailure[] = [];
  const meta = form.meta ?? {};
  for (const [path, label] of G1) {
    const [section, field] = path.split('.');
    const value = (form as any)[section]?.[field];
    const missing = value === null || value === undefined || value === '' || (Array.isArray(value) && !value.length);
    if (missing || meta[path]?.basis === 'NOT_PROVIDED') out.push({ gate: 'G1', message: `${label} is missing`, path });
  }
  if ((form.s3?.five_whys?.length ?? 0) < 3) out.push({ gate: 'G1', message: 'At least 3 Why steps required', path: 's3.five_whys' });
  if (meta['s4.primary_root_cause']?.status !== 'CONFIRMED') {
    out.push({ gate: 'G2', message: 'Root cause not verified', path: 's4.primary_root_cause' });
  }
  const rc = form.s4?.primary_root_cause;
  if (rc?.certainty === 'MOST_LIKELY' && !rc.certainty_rationale) {
    out.push({ gate: 'G2', message: 'Most likely root cause needs a written basis', path: 's4.primary_root_cause' });
  }
  const capa = form.s5?.capa ?? [];
  if (!capa.some((c) => c.type === 'CA')) out.push({ gate: 'G3', message: 'No corrective action defined', path: 's5.capa' });
  if (!capa.some((c) => c.type === 'PA')) out.push({ gate: 'G3', message: 'No preventive action defined', path: 's5.capa' });
  if (form.s2?.severity?.level !== 'MINOR') {
    const unchecked = capa.find((c) => c.type !== 'CORRECTION' && !(c.effectiveness_check?.method && c.effectiveness_check?.expected_change));
    if (unchecked) out.push({ gate: 'G3', message: 'Effectiveness check missing', path: `s5.capa[${unchecked.id}]` });
  }
  const unverified = capa.filter((c) => !['CONFIRMED', 'EDITED'].includes(meta[`s5.capa[${c.id}]`]?.status ?? ''));
  if (unverified.length) {
    out.push({ gate: 'G4', message: `${unverified.length} of ${capa.length} CAPA unverified`, path: `s5.capa[${unverified[0].id}]` });
  }
  const stale = form.stale ?? [];
  if (stale.length) out.push({ gate: 'G6', message: `${stale.length} item${stale.length > 1 ? 's' : ''} need re-evaluation`, path: stale[0] });
  return out;
}

export const selectReadiness = createSelector([selectForm], (form) => (form ? computeReadiness(form) : []));

/** A warning, not a gate: the QP may sign with these open. */
export const selectOpenHighGaps = createSelector([selectForm], (form) =>
  (form?.s4?.evidence_gaps ?? []).filter((g) => g.status === 'OPEN' && g.criticality === 'HIGH'));

export const selectCapaSummary = createSelector([selectForm], (form) => {
  const capa = form?.s5?.capa ?? [];
  const meta = form?.meta ?? {};
  return {
    corrections: capa.filter((c) => c.type === 'CORRECTION').length,
    ca: capa.filter((c) => c.type === 'CA').length,
    pa: capa.filter((c) => c.type === 'PA').length,
    unverified: capa.filter((c) => !['CONFIRMED', 'EDITED'].includes(meta[`s5.capa[${c.id}]`]?.status ?? '')).length,
  };
});

/** A field pulses when it, an enclosing item, or something inside it changed. */
export function isPulsing(pulses: string[], path: string): boolean {
  return pulses.some((p) => p === path || p.startsWith(`${path}.`) || p.startsWith(`${path}[`) || path.startsWith(`${p}.`));
}
