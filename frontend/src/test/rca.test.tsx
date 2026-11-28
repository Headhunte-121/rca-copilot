import { fireEvent, render, screen } from '@testing-library/react';
import { Provider } from 'react-redux';
import { describe, expect, it, vi } from 'vitest';
import type { PatchEvent, RCAFormState } from '../api/types';
import { makeStore } from '../app/store';
import { parseFrames } from '../features/copilot/sseClient';
import { Section3 } from '../features/rca/components/Section3';
import { Section4 } from '../features/rca/components/Section4';
import { Section1 } from '../features/rca/components/Sections12';
import { applyPatch, hydrateFromServer } from '../features/rca/rcaSlice';
import { changedPaths } from '../features/rca/patch';
import { computeReadiness, isPulsing } from '../features/rca/selectors';

const branch = () => ({ state: 'NOT_EVALUATED', ruled_out_justification: null, factors: [] });

function emptyForm(): RCAFormState {
  return {
    schema_version: '1.0',
    record: { thread_id: 't1', version: 3, status: 'READY_FOR_REVIEW', ledger_id: null, committed_at: null, last_saved_at: null },
    s1: { batch_number: 'AT-260901', equipment_ids: ['GLR-204'], affected_quantity: { value: 450, unit: 'kg' } },
    s2: { impact_assessment: {} },
    s3: {
      view_pref: 'FIVE_WHYS',
      five_whys: [
        { id: 'why_1', level: 1, question: 'Why OOS?', finding: 'Impurity high', m_category: 'MEASUREMENT', evidence: [{ kind: 'DOCUMENT_CHUNK', chunk_id: 'D1:p2:b1', page: 2, snippet: 'x' }] },
        { id: 'why_2', level: 2, question: 'Why hot?', finding: 'Valve stuck', m_category: 'MACHINE', evidence: [] },
      ],
      fishbone: { MACHINE: { state: 'FACTORS_IDENTIFIED', ruled_out_justification: null, factors: [{ id: 'fb_1', text: 'Valve sticking', is_primary: true, evidence: [{ kind: 'DOCUMENT_CHUNK', chunk_id: 'D1:p2:b1', page: 2, snippet: 'x' }] }] }, METHOD: branch(), MATERIAL: branch(), MEASUREMENT: branch(), MAN: branch(), MILIEU: branch() },
    },
    s4: { primary_root_cause: { statement: 'PM gap', m_category: 'MACHINE' }, contributing_factors: [], evidence_gaps: [] },
    s5: { capa: [] },
    review: { gap_deferrals: {}, signoff: null },
    meta: {},
    stale: [],
    documents: [],
  } as unknown as RCAFormState;
}

function patch(over: Partial<PatchEvent>): PatchEvent {
  return { from_version: 3, to_version: 4, source: 'AI_EDIT', ops: [], meta_changes: {}, stale: [], record: { status: 'READY_FOR_REVIEW' }, ...over };
}

describe('patch application', () => {
  it('changes exactly the patched fields and bumps the version', () => {
    const store = makeStore();
    store.dispatch(hydrateFromServer(emptyForm()));
    store.dispatch(applyPatch(patch({ ops: [{ op: 'set', path: 's1.batch_number', value: 'AT-260902', old_value: 'AT-260901' }], meta_changes: { 's1.batch_number': { status: 'EDITED' } as never } })));
    const form = store.getState().rca.form! as any;
    expect(form.s1.batch_number).toBe('AT-260902');
    expect(form.s1.equipment_ids).toEqual(['GLR-204']);
    expect(form.meta['s1.batch_number'].status).toBe('EDITED');
    expect(store.getState().rca.version).toBe(4);
  });

  it('handles list items by stable id: set, add at index, remove', () => {
    const store = makeStore();
    store.dispatch(hydrateFromServer(emptyForm()));
    store.dispatch(applyPatch(patch({
      ops: [
        { op: 'set', path: 's3.five_whys[why_2].finding', value: 'Bypass valve sticking' },
        { op: 'add', path: 's5.capa', value: { id: 'capa_1', type: 'CA' } },
        { op: 'remove', path: 's3.five_whys[why_1]' },
      ],
      stale: ['s4.primary_root_cause'],
    })));
    const form = store.getState().rca.form! as any;
    expect(form.s3.five_whys!.map((w: any) => w.id)).toEqual(['why_2']);
    expect(form.s3.five_whys![0].finding).toBe('Bypass valve sticking');
    expect(form.s5.capa![0].id).toBe('capa_1');
    expect(form.stale).toEqual(['s4.primary_root_cause']);
  });

  it('pulses only changed fields, then clears them', () => {
    vi.useFakeTimers();
    const store = makeStore();
    store.dispatch(hydrateFromServer(emptyForm()));
    store.dispatch(applyPatch(patch({ ops: [{ op: 'set', path: 's1.batch_number', value: 'X' }] })));
    expect(store.getState().rca.pulses).toEqual(['s1.batch_number']);
    expect(store.getState().ui.announcement).toBe('');
    vi.advanceTimersByTime(1600);
    expect(store.getState().rca.pulses).toEqual([]);
    vi.useRealTimers();
  });

  it('derives paths from ops', () => {
    expect(changedPaths([{ op: 'add', path: 's5.capa', value: { id: 'capa_9' } }, { op: 'mark_stale', paths: ['s4.primary_root_cause'] }])).toEqual(['s5.capa[capa_9]', 's4.primary_root_cause']);
    expect(isPulsing(['s3.five_whys[why_3].finding'], 's3.five_whys[why_3]')).toBe(true);
    expect(isPulsing(['s1.batch_number'], 's1.api_name')).toBe(false);
  });
});

describe('readiness checklist', () => {
  it('lists unmet gates, with no blanket pass', () => {
    const gates = computeReadiness(emptyForm()).map((f) => f.gate);
    expect(gates).toContain('G1');
    expect(gates).toContain('G2');
    expect(gates).toContain('G3');
  });

  it('counts unverified CAPA, and open high gaps warn without blocking', () => {
    const form = emptyForm() as any;
    form.s5.capa = [{ id: 'capa_1', type: 'CA' }, { id: 'capa_2', type: 'PA' }];
    form.meta['s5.capa[capa_2]'] = { status: 'CONFIRMED' };
    form.s4.evidence_gaps = [{ id: 'gap_1', status: 'OPEN', criticality: 'HIGH' }];
    const out = computeReadiness(form);
    expect(out.find((f) => f.gate === 'G4')?.message).toBe('1 of 2 CAPA unverified');
    expect(out.find((f) => f.gate === 'G5')).toBeUndefined();
  });

  it('needs a basis for a most likely cause and a check on CA and PA, not on corrections', () => {
    const form = emptyForm() as any;
    form.s4.primary_root_cause.certainty = 'MOST_LIKELY';
    form.s5.capa = [{ id: 'capa_1', type: 'CORRECTION' }];
    const messages = computeReadiness(form).map((f) => f.message);
    expect(messages).toContain('Most likely root cause needs a written basis');
    expect(messages).not.toContain('Effectiveness check missing');

    form.s5.capa = [{ id: 'capa_2', type: 'CA' }];
    expect(computeReadiness(form).find((f) => f.message === 'Effectiveness check missing')?.path).toBe('s5.capa[capa_2]');
    form.s2.severity = { level: 'MINOR' };
    expect(computeReadiness(form).map((f) => f.message)).not.toContain('Effectiveness check missing');
  });
});

describe('SSE frames', () => {
  it('parses complete frames, skips heartbeats and keeps the remainder', () => {
    const { events, rest } = parseFrames('event: patch\ndata: {"a":1}\n\n: heartbeat\n\nevent: run.comp');
    expect(events).toEqual([{ event: 'patch', data: { a: 1 } }]);
    expect(rest).toBe('event: run.comp');
  });
});

describe('sections appear only after AI analysis', () => {
  it('shows only key fields as awaiting placeholders before analysis', () => {
    const store = makeStore();
    store.dispatch(hydrateFromServer({ ...emptyForm(), meta: {} }));
    render(<Provider store={store}><Section1 /></Provider>);
    expect(screen.getByRole('heading', { name: /API Batch & Process Context/ })).toBeInTheDocument();
    expect(screen.getByText('Batch / lot number')).toBeInTheDocument();
    expect(screen.getAllByText('Awaiting AI extraction…')).toHaveLength(2);
    expect(screen.queryByText('Deviation Ref #')).not.toBeInTheDocument();
  });

  it('expands after analysis: values shown, empty required flagged, empty optional hidden', () => {
    const store = makeStore();
    store.dispatch(hydrateFromServer({ ...emptyForm(), meta: { 's1.batch_number': { basis: 'EXTRACTED', status: 'AI_SUGGESTED' } } } as unknown as RCAFormState));
    render(<Provider store={store}><Section1 /></Provider>);
    expect(screen.getByText('AT-260901')).toBeInTheDocument();
    expect(screen.getByText('Deviation Ref #')).toBeInTheDocument();
    expect(screen.getAllByText('Not provided in source').length).toBeGreaterThan(0);
    expect(screen.queryByText('Incident source')).not.toBeInTheDocument();
  });
});

describe('evidence gaps', () => {
  const gap = (id: string, criticality: string, status = 'OPEN', linked_paths: string[] = []) => ({ id, criticality, status, description: `Gap ${id}`, linked_paths });

  function withGaps() {
    const store = makeStore();
    const form = emptyForm();
    form.s4!.evidence_gaps = [gap('gap_1', 'HIGH'), gap('gap_2', 'MEDIUM', 'OPEN', ['s3.five_whys[why_2]']), gap('gap_3', 'LOW'), gap('gap_4', 'HIGH', 'DEFERRED')] as never;
    store.dispatch(hydrateFromServer(form));
    return store;
  }

  it('shows blockers first and folds the rest', () => {
    const { container } = render(<Provider store={withGaps()}><Section4 /></Provider>);
    expect(screen.getByText('3 open evidence gaps')).toBeInTheDocument();
    expect(screen.getByText('1 high priority')).toBeInTheDocument();
    expect(screen.getByText('2 other evidence checks')).toBeInTheDocument();
    expect(screen.getByText('1 resolved or deferred')).toBeInTheDocument();
    expect(screen.getByText('Gap gap_1').closest('details')).toBeNull();
    expect(screen.getByText('Gap gap_2').closest('details')).not.toBeNull();
    expect(container.querySelectorAll('details[open]')).toHaveLength(0);
  });

  it('shows open requests on the claim they test', () => {
    render(<Provider store={withGaps()}><Section3 /></Provider>);
    expect(screen.getAllByText('1 evidence request')).toHaveLength(1);
  });
});

describe('AT-10 methodology toggle', () => {
  it('switches views without losing data and renders all six categories', () => {
    const store = makeStore();
    store.dispatch(hydrateFromServer(emptyForm()));
    render(<Provider store={store}><Section3 /></Provider>);
    expect(screen.getByText('Impurity high')).toBeInTheDocument();
    expect(screen.getByText('No documentary evidence')).toBeInTheDocument();
    expect(screen.queryByText('Systemic root cause')).not.toBeInTheDocument(); // the last Why has no evidence

    fireEvent.click(screen.getByRole('button', { name: 'Fishbone (6M)' }));
    for (const label of ['Machine', 'Method', 'Material', 'Measurement', 'Man', 'Milieu (Environment)']) {
      expect(screen.getByRole('heading', { name: label })).toBeInTheDocument();
    }
    expect(screen.getByText('1 factor identified')).toBeInTheDocument();
    expect(screen.getAllByText('Not evaluated')).toHaveLength(5);

    fireEvent.click(screen.getByRole('button', { name: '5 Whys' }));
    expect(screen.getByText('Valve stuck')).toBeInTheDocument();
    expect((store.getState().rca.form as any).s3.five_whys).toHaveLength(2);
  });

  it('labels the last Why as the systemic root cause only when it has evidence', () => {
    const store = makeStore();
    const form = emptyForm() as any;
    form.s3.five_whys[1].evidence = [{ kind: 'DOCUMENT_CHUNK', chunk_id: 'D1:p2:b2', page: 2, snippet: 'y' }];
    store.dispatch(hydrateFromServer(form));
    render(<Provider store={store}><Section3 /></Provider>);
    expect(screen.getByText('Systemic root cause')).toBeInTheDocument();
  });

  it('labels a branch with only uncited factors as suspected', () => {
    const store = makeStore();
    const form = emptyForm() as any;
    form.s3.fishbone.METHOD = { state: 'SUSPECTED', ruled_out_justification: null, factors: [{ id: 'fb_2', text: 'Charge order', is_primary: false, evidence: [] }] };
    store.dispatch(hydrateFromServer(form));
    render(<Provider store={store}><Section3 /></Provider>);
    fireEvent.click(screen.getByRole('button', { name: 'Fishbone (6M)' }));
    expect(screen.getByText('1 factor suspected')).toBeInTheDocument();
  });

  it('counts cited and uncited factors separately on one branch', () => {
    const store = makeStore();
    const form = emptyForm() as any;
    form.s3.fishbone.MACHINE.factors.push({ id: 'fb_2', text: 'Seal wear', is_primary: false, evidence: [] });
    store.dispatch(hydrateFromServer(form));
    render(<Provider store={store}><Section3 /></Provider>);
    fireEvent.click(screen.getByRole('button', { name: 'Fishbone (6M)' }));
    expect(screen.getByText('1 identified, 1 suspected')).toBeInTheDocument();
  });
});
