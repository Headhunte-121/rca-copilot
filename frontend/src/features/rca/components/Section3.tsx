import { Beaker, Cog, FileWarning, Gauge, Trees, Users, Workflow } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useAppDispatch, useAppSelector } from '../../../app/hooks';
import type { FiveWhy } from '../../../api/types';
import { cx, EvidencePopover, inputClass, MetaIndicators, Pill, scrollToPath } from '../../../components/primitives';
import { methodologyViewChanged } from '../../ui/uiSlice';
import { M_LABELS, M_ORDER, type MKey } from '../labels';
import { selectMeta, selectS3, selectS4, selectStale } from '../selectors';
import { Placeholder, SectionCard, StaleChip, useDiffSave, useIsEditing, usePulse } from './common';

const ICONS: Record<MKey, typeof Cog> = { MACHINE: Cog, METHOD: Workflow, MATERIAL: Beaker, MEASUREMENT: Gauge, MAN: Users, MILIEU: Trees };

function WhyCard({ why, isLast, draft, setDraft }: { why: FiveWhy; isLast: boolean; draft?: { question: string; finding: string }; setDraft: (d: { question: string; finding: string }) => void }) {
  const path = `s3.five_whys[${why.id}]`;
  const meta = useAppSelector(selectMeta)[path];
  const stale = useAppSelector(selectStale).includes(path);
  const pulse = usePulse(path);
  const evidence = why.evidence ?? [];
  const inferred = meta?.basis === 'INFERRED' || evidence.length === 0;
  const requests = useAppSelector(selectS4)?.evidence_gaps?.filter((g) => g.status === 'OPEN' && g.linked_paths?.includes(path)) ?? [];

  return (
    <li className="relative flex gap-3" data-path={path}>
      <div className="flex flex-col items-center">
        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-indigo-700 text-xs font-semibold text-white">{why.level}</span>
        {!isLast && <span className="w-px flex-1 bg-slate-300" aria-hidden />}
      </div>
      <div className={cx('group mb-3 min-w-0 flex-1 rounded-lg border bg-white p-3', stale ? 'border-amber-500' : inferred ? 'border-dashed border-slate-400' : 'border-slate-200', pulse)}>
        {draft ? (
          <div className="space-y-1.5">
            <input aria-label={`Why ${why.level} question`} className={inputClass} value={draft.question} onChange={(e) => setDraft({ ...draft, question: e.target.value })} />
            <textarea aria-label={`Why ${why.level} finding`} rows={2} className={inputClass} value={draft.finding} onChange={(e) => setDraft({ ...draft, finding: e.target.value })} />
          </div>
        ) : (
          <>
            <p className="text-xs font-medium text-slate-700">{why.question}</p>
            <p className="mt-0.5 text-sm text-slate-900">{why.finding}</p>
          </>
        )}
        <div className="mt-2 flex flex-wrap items-center gap-1.5">
          {why.m_category && <Pill tone="slate">{M_LABELS[why.m_category]}</Pill>}
          {isLast && !inferred && <Pill tone="indigo">Systemic root cause</Pill>}
          {evidence.length ? (
            evidence.map((e) => (
              <EvidencePopover key={e.chunk_id} evidence={[e]}>
                <button type="button" className="rounded border border-slate-300 bg-slate-50 px-1.5 py-0.5 font-mono text-[11px] text-slate-800 hover:bg-slate-100">
                  {e.chunk_id?.split(':')[0]} · p{e.page}
                </button>
              </EvidencePopover>
            ))
          ) : (
            <span className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-900">
              <FileWarning size={11} aria-hidden /> No documentary evidence
            </span>
          )}
          {requests.length > 0 && (
            <button type="button" onClick={() => scrollToPath(`s4.evidence_gaps[${requests[0].id}]`)} className="rounded border border-slate-300 bg-slate-50 px-1.5 py-0.5 text-[11px] text-slate-800 hover:bg-slate-100">
              {requests.length} evidence request{requests.length > 1 ? 's' : ''}
            </button>
          )}
          <MetaIndicators meta={meta} evidence={[]} quiet />
          <StaleChip path={path} />
        </div>
      </div>
    </li>
  );
}

function FishboneCard({ m }: { m: MKey }) {
  const dispatch = useAppDispatch();
  const s3 = useAppSelector(selectS3)!;
  const s4 = useAppSelector(selectS4);
  const branch = s3.fishbone?.[m];
  const path = `s3.fishbone.${m}`;
  const pulse = usePulse(path);
  const Icon = ICONS[m];
  const factors = branch?.factors ?? [];
  const isPrimary = factors.some((f) => f.is_primary) || s4?.primary_root_cause?.m_category === m;
  const cited = factors.filter((f) => f.evidence?.length).length;
  const suspected = factors.length - cited;
  const count = `${factors.length} factor${factors.length > 1 ? 's' : ''}`;
  const stateLabel = branch?.state === 'RULED_OUT' ? 'Ruled out'
    : !factors.length ? 'Not evaluated'
    : !cited ? `${count} suspected`
    : !suspected ? `${count} identified`
    : `${cited} identified, ${suspected} suspected`;

  const jump = () => {
    const why = s3.five_whys?.find((w) => w.m_category === m);
    if (why) {
      dispatch(methodologyViewChanged('FIVE_WHYS'));
      setTimeout(() => scrollToPath(`s3.five_whys[${why.id}]`), 30);
    }
  };

  return (
    <div data-path={path} className={cx('rounded-lg border bg-white p-3', isPrimary && factors.length ? 'border-indigo-400 shadow-[0_0_0_3px] shadow-indigo-100' : 'border-slate-200', pulse)}>
      <div className="flex items-center justify-between gap-2">
        <h3 className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
          <Icon size={14} aria-hidden /> {M_LABELS[m]}
        </h3>
        <Pill tone={branch?.state === 'RULED_OUT' || !factors.length ? 'slate' : cited ? 'indigo' : 'amber'}>{stateLabel}</Pill>
      </div>
      {branch?.state === 'RULED_OUT' && <p className="mt-1.5 text-xs text-slate-700">{branch.ruled_out_justification}</p>}
      {branch?.state === 'RULED_OUT' && (branch.ruled_out_evidence?.length ?? 0) > 0 && (
        <div className="mt-1 flex flex-wrap gap-1">
          {branch.ruled_out_evidence?.map((e) => (
            <EvidencePopover key={e.chunk_id} evidence={[e]}>
              <button type="button" className="rounded border border-slate-300 bg-slate-50 px-1.5 py-0.5 font-mono text-[11px] text-slate-800 hover:bg-slate-100">
                {e.chunk_id?.split(':')[0]} · p{e.page}
              </button>
            </EvidencePopover>
          ))}
        </div>
      )}
      <ul className="mt-2 flex flex-wrap gap-1">
        {factors.map((f) => (
          <li key={f.id}>
            <button type="button" onClick={jump} className={cx('rounded-lg border px-2 py-1 text-left text-xs', f.is_primary ? 'border-indigo-300 bg-indigo-50 font-medium text-indigo-900' : 'border-slate-300 bg-slate-50 text-slate-800', !f.evidence?.length && 'border-dashed')}>
              {f.text}
            </button>
          </li>
        ))}
      </ul>
      <div className="mt-1.5"><StaleChip path={path} /></div>
    </div>
  );
}

export function Section3() {
  const dispatch = useAppDispatch();
  const s3 = useAppSelector(selectS3);
  const view = useAppSelector((s) => s.ui.methodologyView);
  const editing = useIsEditing('s3');
  const save = useDiffSave();
  const [drafts, setDrafts] = useState<Record<string, { question: string; finding: string }>>({});

  useEffect(() => {
    if (editing && s3) {
      setDrafts(Object.fromEntries((s3.five_whys ?? []).map((w) => [w.id, { question: w.question, finding: w.finding }])));
      dispatch(methodologyViewChanged('FIVE_WHYS'));
    }
  }, [editing]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!s3) return null;
  const whys = s3.five_whys ?? [];

  const onSave = () => {
    const values: Record<string, unknown> = {};
    for (const w of whys) {
      const d = drafts[w.id];
      if (d) {
        values[`s3.five_whys[${w.id}].question`] = d.question;
        values[`s3.five_whys[${w.id}].finding`] = d.finding;
      }
    }
    save(values);
  };

  const toggle = (
    <div role="group" aria-label="Methodology view" className="inline-flex rounded-md border border-slate-300 p-0.5">
      {(['FIVE_WHYS', 'FISHBONE'] as const).map((v) => (
        <button key={v} type="button" aria-pressed={view === v} onClick={() => dispatch(methodologyViewChanged(v))} className={cx('rounded px-2.5 py-1 text-xs font-medium', view === v ? 'bg-indigo-700 text-white' : 'text-slate-700 hover:bg-slate-100')}>
          {v === 'FIVE_WHYS' ? '5 Whys' : 'Fishbone (6M)'}
        </button>
      ))}
    </div>
  );

  return (
    <SectionCard
      id="s3"
      number={3}
      title="Investigation Methodology"
      stages={['causal']}
      hasContent={whys.length > 0}
      onSave={onSave}
      actions={toggle}
      preview={<Placeholder label="5 Whys & Fishbone (6M)" text="AI will build the causal analysis from the evidence…" tall wide />}
    >
      {view === 'FIVE_WHYS' ? (
        <ol data-path="s3.five_whys" aria-label="5 Whys ladder">
          {whys.map((w, i) => (
            <WhyCard key={w.id} why={w} isLast={i === whys.length - 1} draft={editing ? drafts[w.id] : undefined} setDraft={(d) => setDrafts({ ...drafts, [w.id]: d })} />
          ))}
        </ol>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {M_ORDER.map((m) => <FishboneCard key={m} m={m} />)}
        </div>
      )}
    </SectionCard>
  );
}
