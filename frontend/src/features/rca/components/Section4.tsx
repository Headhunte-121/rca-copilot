import { Check, MessageSquare, ShieldQuestion, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useAppDispatch, useAppSelector } from '../../../app/hooks';
import { review } from '../../../app/thunks';
import type { EvidenceGapItem } from '../../../api/types';
import { Button, cx, inputClass, MetaIndicators, Pill, scrollToPath } from '../../../components/primitives';
import { composerPrefilled } from '../../ui/uiSlice';
import { formatUtcTime, M_LABELS, pathLabel } from '../labels';
import { selectForm, selectIsCommitted, selectMeta, selectS4 } from '../selectors';
import { Placeholder, SectionCard, StaleChip, useDiffSave, useIsEditing, usePulse } from './common';

const CRIT_TONE = { HIGH: 'red', MEDIUM: 'amber', LOW: 'slate' } as const;
const CRIT_LABEL = { HIGH: 'HIGH', MEDIUM: 'MED', LOW: 'LOW' } as const;

function GapRow({ gap }: { gap: EvidenceGapItem }) {
  const dispatch = useAppDispatch();
  const path = `s4.evidence_gaps[${gap.id}]`;
  const form = useAppSelector(selectForm);
  const committed = useAppSelector(selectIsCommitted);
  const isQp = useAppSelector((s) => s.session.user?.role === 'QP_APPROVER');
  const pulse = usePulse(path);
  const [mode, setMode] = useState<null | 'RESOLVE' | 'DEFER'>(null);
  const [note, setNote] = useState('');
  const deferral = form?.review?.gap_deferrals?.[gap.id];

  const submit = async () => {
    if (mode && note.trim() && (await dispatch(review(path, mode, note.trim())))) setMode(null);
  };

  return (
    <li data-path={path} className={cx('rounded-lg border border-slate-200 bg-white p-3', gap.status !== 'OPEN' && 'bg-slate-50', pulse)}>
      <div className="flex flex-wrap items-start gap-2">
        <Pill tone={CRIT_TONE[gap.criticality as keyof typeof CRIT_TONE]}>{CRIT_LABEL[gap.criticality as keyof typeof CRIT_LABEL]}</Pill>
        <div className="min-w-0 flex-1">
          <p className="text-sm text-slate-900">{gap.description}</p>
          {gap.required_evidence && <p className="mt-0.5 text-xs text-slate-700">Needed: {gap.required_evidence}</p>}
          <div className="mt-1 flex flex-wrap items-center gap-1.5">
            {gap.linked_paths?.map((p) => (
              <button key={p} type="button" onClick={() => scrollToPath(p)} className="rounded border border-slate-300 bg-slate-50 px-1.5 py-0.5 text-[11px] text-slate-800 hover:bg-slate-100">
                {pathLabel(p, form)}
              </button>
            ))}
            {gap.status === 'RESOLVED' && <Pill tone="green"><Check size={11} aria-hidden /> Resolved</Pill>}
            {gap.status === 'DEFERRED' && <Pill tone="slate">Deferred</Pill>}
            <StaleChip path={path} />
          </div>
          {gap.resolution_note && <p className="mt-1 text-xs text-slate-700">Evidence reviewed: {gap.resolution_note}</p>}
          {deferral && <p className="mt-1 text-xs text-slate-700">Justification ({deferral.by_name}): {deferral.justification}</p>}
        </div>
        {gap.status === 'OPEN' && !committed && !mode && (
          <div className="flex flex-wrap gap-1">
            <Button onClick={() => { setMode('RESOLVE'); setNote(''); }}>Mark resolved</Button>
            {isQp && <Button onClick={() => { setMode('DEFER'); setNote(''); }}>Defer</Button>}
            <Button variant="ghost" onClick={() => dispatch(composerPrefilled(`About the gap "${gap.description}": `))}>
              <MessageSquare size={12} aria-hidden /> Ask Copilot
            </Button>
          </div>
        )}
      </div>
      {mode && (
        <div className="mt-2 flex flex-wrap gap-2">
          <input
            autoFocus
            aria-label={mode === 'RESOLVE' ? 'Evidence reviewed' : 'QP justification'}
            placeholder={mode === 'RESOLVE' ? 'Reference or note of the evidence reviewed' : 'Why it can proceed without this: what was checked, remaining risk'}
            className={cx(inputClass, 'min-w-48 flex-1')}
            value={note}
            onChange={(e) => setNote(e.target.value)}
          />
          <Button variant="primary" disabled={!note.trim()} onClick={submit}>{mode === 'RESOLVE' ? 'Mark resolved' : 'Defer'}</Button>
          <Button variant="ghost" onClick={() => setMode(null)}>Cancel</Button>
        </div>
      )}
    </li>
  );
}

function GapGroup({ title, gaps }: { title: string; gaps: EvidenceGapItem[] }) {
  if (!gaps.length) return null;
  return (
    <details className="mt-2">
      <summary className="cursor-pointer text-sm font-medium text-slate-800">{title}</summary>
      <ul className="mt-2 space-y-2">{gaps.map((g) => <GapRow key={g.id} gap={g} />)}</ul>
    </details>
  );
}

export function Section4() {
  const dispatch = useAppDispatch();
  const s4 = useAppSelector(selectS4);
  const meta = useAppSelector(selectMeta);
  const committed = useAppSelector(selectIsCommitted);
  const running = useAppSelector((s) => s.chat.runState === 'running');
  const scanned = useAppSelector((s) => s.rca.form?.record.status !== 'PENDING_INVESTIGATION');
  const editing = useIsEditing('s4');
  const save = useDiffSave();
  const [d, setD] = useState({ statement: '', rationale: '', certainty: 'MOST_LIKELY', basis: '' });
  const rcPath = 's4.primary_root_cause';
  const rcPulse = usePulse(rcPath);
  const rationalePulse = usePulse('s4.mechanistic_rationale');

  useEffect(() => {
    if (editing && s4) {
      const cause = s4.primary_root_cause;
      setD({ statement: cause?.statement ?? '', rationale: s4.mechanistic_rationale ?? '', certainty: cause?.certainty ?? 'MOST_LIKELY', basis: cause?.certainty_rationale ?? '' });
    }
  }, [editing]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!s4) return null;
  const rc = s4.primary_root_cause;
  const rcMeta = meta[rcPath];
  const gaps = s4.evidence_gaps ?? [];
  const open = gaps.filter((g) => g.status === 'OPEN').length;
  const high = gaps.filter((g) => g.status === 'OPEN' && g.criticality === 'HIGH');
  const checks = gaps.filter((g) => g.status === 'OPEN' && g.criticality !== 'HIGH');
  const closed = gaps.filter((g) => g.status !== 'OPEN');

  const onSave = () => {
    save({
      [rcPath]: d.statement ? { statement: d.statement, m_category: rc?.m_category ?? null, certainty: d.certainty, certainty_rationale: d.basis.trim() || null } : rc ?? null,
      's4.mechanistic_rationale': d.rationale || null,
    });
  };

  const reject = async () => {
    await dispatch(review(rcPath, 'REJECT'));
    dispatch(composerPrefilled('Propose alternative root causes, because '));
  };

  return (
    <SectionCard
      id="s4"
      number={4}
      title="Root Cause Synthesis & Evidence Gaps"
      stages={['causal', 'gaps']}
      hasContent={Boolean(rc) || gaps.length > 0}
      onSave={onSave}
      editable={Boolean(rc)}
      preview={
        <>
          <Placeholder label="Primary root cause" text="Awaiting AI analysis…" />
          <Placeholder label="Evidence gaps" text="Scan pending…" />
        </>
      }
    >
      <div data-path={rcPath} className={cx('rounded-lg border p-3', rcMeta?.status === 'CONFIRMED' ? 'border-green-300 bg-green-50/40' : 'border-slate-200 bg-slate-50/50', rcMeta?.basis === 'INFERRED' && rcMeta?.status !== 'CONFIRMED' && 'border-dashed border-slate-400', rcPulse)}>
        {rc || editing ? (
          <>
            <div className="mb-1 flex flex-wrap items-center gap-2">
              {rcMeta?.status === 'CONFIRMED' ? (
                <Pill tone="green"><Check size={11} aria-hidden /> Confirmed by {rcMeta.updated_by_name} · {formatUtcTime(rcMeta.updated_at).slice(0, 5)} UTC</Pill>
              ) : rcMeta?.status === 'REJECTED' ? (
                <Pill tone="red"><X size={11} aria-hidden /> Rejected</Pill>
              ) : (
                <Pill tone="amber">AI suggested — pending verification</Pill>
              )}
              {rc?.certainty && <Pill tone={rc.certainty === 'ACTUAL' ? 'indigo' : 'amber'}>{rc.certainty === 'ACTUAL' ? 'Actual cause' : 'Most likely cause'}</Pill>}
              {rc?.m_category && <Pill tone="slate">{M_LABELS[rc.m_category]}</Pill>}
              <MetaIndicators meta={{ ...rcMeta, status: undefined }} />
              <StaleChip path={rcPath} />
            </div>
            {editing ? (
              <div className="space-y-2">
                <textarea aria-label="Primary root cause" rows={2} className={inputClass} value={d.statement} onChange={(e) => setD({ ...d, statement: e.target.value })} />
                <select aria-label="Root cause certainty" className={inputClass} value={d.certainty} onChange={(e) => setD({ ...d, certainty: e.target.value })}>
                  <option value="ACTUAL">Actual cause: established by evidence</option>
                  <option value="MOST_LIKELY">Most likely cause: true cause not established</option>
                </select>
                <textarea aria-label="Basis for certainty" rows={2} placeholder="What supports this, and what remains unverified" className={inputClass} value={d.basis} onChange={(e) => setD({ ...d, basis: e.target.value })} />
              </div>
            ) : (
              <>
                <p className="text-base font-semibold text-slate-900">{rc?.statement}</p>
                {rc?.certainty_rationale && <p className="mt-1 text-xs text-slate-700">Basis: {rc.certainty_rationale}</p>}
              </>
            )}
          </>
        ) : (
          <p className={cx('text-sm italic text-slate-500', running && 'animate-pulse')}>Awaiting root cause determination…</p>
        )}
        {(s4.mechanistic_rationale || editing) && (
          <div data-path="s4.mechanistic_rationale" className={cx('mt-2 rounded border-l-4 border-indigo-300 bg-white py-1.5 pl-3 pr-2', rationalePulse)}>
            <p className="flex flex-wrap items-center gap-2 text-xs font-medium text-slate-700">Mechanistic rationale <StaleChip path="s4.mechanistic_rationale" /></p>
            {editing ? (
              <textarea aria-label="Mechanistic rationale" rows={2} className={inputClass} value={d.rationale} onChange={(e) => setD({ ...d, rationale: e.target.value })} />
            ) : (
              <p className="text-sm text-slate-800">{s4.mechanistic_rationale}</p>
            )}
          </div>
        )}
        {(s4.contributing_factors?.length ?? 0) > 0 && (
          <div className="mt-2">
            <p className="mb-1 text-xs font-medium text-slate-700">Contributing factors</p>
            <ul className="flex flex-wrap gap-1">
              {s4.contributing_factors?.map((f) => (
                <li key={f.id} className="rounded-full border border-slate-300 bg-white px-2 py-0.5 text-xs text-slate-800">{f.text}</li>
              ))}
            </ul>
          </div>
        )}
        {rc && !committed && !editing && rcMeta?.status !== 'CONFIRMED' && (
          <div className="mt-3 flex flex-wrap gap-2">
            <Button variant="primary" disabled={running} onClick={() => dispatch(review(rcPath, 'CONFIRM'))}>
              <Check size={13} aria-hidden /> Confirm root cause
            </Button>
            <Button disabled={running} onClick={reject}>Reject & propose alternatives</Button>
          </div>
        )}
      </div>

      <div className="mt-4" data-path="s4.evidence_gaps">
        <div className="mb-2 flex flex-wrap items-center gap-2">
          <ShieldQuestion size={15} className="text-slate-700" aria-hidden />
          {!scanned ? (
            <span className="text-sm text-slate-600">Scan pending</span>
          ) : open > 0 ? (
            <>
              <Pill tone="amber">{open} open evidence gap{open > 1 ? 's' : ''}</Pill>
              {high.length > 0 && <span className="text-xs text-slate-700">{high.length} high priority</span>}
            </>
          ) : (
            <span className="text-sm text-slate-800">
              No open evidence gaps identified by AI scan. <span className="text-xs text-slate-600">This does not establish audit readiness.</span>
            </span>
          )}
        </div>
        <ul className="space-y-2">{high.map((g) => <GapRow key={g.id} gap={g} />)}</ul>
        <GapGroup title={`${checks.length} other evidence check${checks.length > 1 ? 's' : ''}`} gaps={checks} />
        <GapGroup title={`${closed.length} resolved or deferred`} gaps={closed} />
      </div>
    </SectionCard>
  );
}
