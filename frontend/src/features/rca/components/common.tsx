import { AlertTriangle, Check, Pencil, RotateCcw, X } from 'lucide-react';
import type { ReactNode } from 'react';
import { useAppDispatch, useAppSelector } from '../../../app/hooks';
import { review, sendMessage, submitOps } from '../../../app/thunks';
import type { PatchOp } from '../../../api/types';
import { Button, cx, MetaIndicators, NotProvidedChip, scrollToPath } from '../../../components/primitives';
import { editingChanged } from '../../ui/uiSlice';
import { getAt } from '../patch';
import { isPulsing, selectIsCommitted, selectMeta, selectPulses, selectStale } from '../selectors';

const STAGE_LABEL: Record<string, string> = { intake: 'Reading document', causal: 'Building 5 Whys', gaps: 'Scanning gaps', capa: 'Drafting CAPA' };

export function usePulse(path: string): string {
  const pulses = useAppSelector(selectPulses);
  return isPulsing(pulses, path) ? 'pulse-field' : '';
}

export function useIsEditing(section: string): boolean {
  return useAppSelector((s) => s.ui.editingSection === section);
}

/** True once the AI has written anything under this path prefix, including an explicit NOT_PROVIDED. */
export function useHasAnalysis(prefix: string): boolean {
  return useAppSelector((s) => Object.keys(s.rca.form?.meta ?? {}).some((k) => k.startsWith(prefix)));
}

/** A grey "awaiting" box shown before analysis, as in the reference demo. */
export function Placeholder({ label, text, tall, wide }: { label: string; text: string; tall?: boolean; wide?: boolean }) {
  const running = useAppSelector((s) => s.chat.runState === 'running');
  return (
    <div className={wide ? 'sm:col-span-2' : ''}>
      <p className="mb-1.5 text-sm font-medium text-slate-800">{label}</p>
      <p className={cx('rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-3 text-sm text-slate-500', tall && 'min-h-28', running && 'animate-pulse')}>{text}</p>
    </div>
  );
}

/** A flat section: a few awaiting fields until AI analysis fills it, then the full section expands. */
export function SectionCard({ id, number, title, stages, children, hasContent, preview, editable = true, onSave, actions }: {
  id: string; number: number; title: string; stages: string[]; children: ReactNode; hasContent: boolean; preview: ReactNode; editable?: boolean; onSave?: () => void; actions?: ReactNode;
}) {
  const dispatch = useAppDispatch();
  const editing = useIsEditing(id);
  const committed = useAppSelector(selectIsCommitted);
  const running = useAppSelector((s) => s.chat.runState === 'running');
  const progress = useAppSelector((s) => s.chat.progress);
  const failed = useAppSelector((s) => s.rca.runState.failedStages);
  const error = useAppSelector((s) => (s.ui.editingSection === id ? s.ui.sectionError : null));
  const myFailed = stages.filter((x) => failed.includes(x));
  const active = progress.find((p) => stages.includes(p.node) && p.status === 'running');
  const open = hasContent || editing;

  return (
    <section aria-labelledby={`${id}-title`} className="group/section">
      <header className="flex min-h-8 items-center justify-between gap-2">
        <h2 id={`${id}-title`} className="text-sm font-semibold uppercase tracking-wide text-slate-500">
          {number}. {title}
        </h2>
        <div className="flex items-center gap-2">
          {active && running && <span className="animate-pulse text-xs text-indigo-800">{STAGE_LABEL[active.node]}…</span>}
          {open && actions}
          {open && !committed && editable && !editing && (
            <Button variant="ghost" aria-label={`Edit ${title}`} disabled={running} className="focus:opacity-100 md:opacity-0 md:group-hover/section:opacity-100" onClick={() => dispatch(editingChanged(id))}>
              <Pencil size={13} aria-hidden />
            </Button>
          )}
          {editing && (
            <>
              <Button variant="ghost" onClick={() => dispatch(editingChanged(null))}>
                <X size={13} aria-hidden /> Cancel
              </Button>
              <Button variant="primary" onClick={onSave}>
                <Check size={13} aria-hidden /> Save
              </Button>
            </>
          )}
        </div>
      </header>
      {error && <p role="alert" className="mt-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">{error}</p>}
      {myFailed.length > 0 && !running && (
        <div className="mt-2 flex items-center justify-between gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
          <span>This section could not be completed.</span>
          <Button onClick={() => dispatch(sendMessage({ retryStages: myFailed, silent: true }))}>
            <RotateCcw size={12} aria-hidden /> Retry
          </Button>
        </div>
      )}
      {!open && <div className="grid gap-x-6 gap-y-4 pt-3 sm:grid-cols-2">{preview}</div>}
      <div className="section-body" data-open={open}>
        <div>{open && <div className="pt-3">{children}</div>}</div>
      </div>
    </section>
  );
}

export function Field({ label, path, required, children, wide, empty }: {
  label: string; path: string; required?: boolean; children: ReactNode; wide?: boolean; empty?: boolean;
}) {
  const meta = useAppSelector(selectMeta)[path];
  const pulse = usePulse(path);
  const form = useAppSelector((s) => s.rca.form);
  const editing = useAppSelector((s) => s.ui.editingSection === path.split('.')[0]);
  // Optional fields the source doesn't cover stay out of the way; required ones must show they are missing.
  if (empty && !required && !editing) return null;
  const notProvided = meta?.basis === 'NOT_PROVIDED' || empty;
  const gap = form?.s4?.evidence_gaps?.find((g) => (g.linked_paths ?? []).includes(path));

  return (
    <div className={cx('group', wide && 'sm:col-span-2')} data-path={path}>
      <div className="mb-1.5 flex flex-wrap items-center justify-between gap-x-2">
        <span className="text-sm font-medium text-slate-800">
          {label}
          {required && (
            <span className="ml-1.5 inline-block h-1.5 w-1.5 rounded-full bg-indigo-600 align-middle" title="Required at commit" aria-label="Required at commit" />
          )}
        </span>
        {!editing && !notProvided && <MetaIndicators meta={meta} quiet />}
      </div>
      <div className={cx('min-h-11 rounded-lg border bg-white px-3.5 py-2.5 text-sm text-slate-900', meta?.basis === 'INFERRED' ? 'border-dashed border-slate-400' : 'border-sky-200', pulse, editing && 'border-transparent p-0')}>
        {editing || !notProvided ? children : <NotProvidedChip onClick={gap ? () => scrollToPath(`s4.evidence_gaps[${gap.id}]`) : undefined} />}
      </div>
    </div>
  );
}

/** "Needs re-evaluation" chip with the human way out: confirm as still valid. */
export function StaleChip({ path }: { path: string }) {
  const dispatch = useAppDispatch();
  const stale = useAppSelector(selectStale);
  const committed = useAppSelector(selectIsCommitted);
  if (!stale.includes(path) || committed) return null;
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className="inline-flex items-center gap-1 rounded-full border border-amber-400 bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
        <AlertTriangle size={11} aria-hidden /> Needs re-evaluation
      </span>
      <button type="button" className="text-[11px] text-indigo-800 underline underline-offset-2" onClick={() => dispatch(review(path, 'CONFIRM'))}>
        Still valid
      </button>
    </span>
  );
}

/** Save only what changed: diff ops with old_value. */
export function useDiffSave() {
  const dispatch = useAppDispatch();
  const form = useAppSelector((s) => s.rca.form);
  return (values: Record<string, unknown>) => {
    const ops: PatchOp[] = [];
    for (const [path, value] of Object.entries(values)) {
      const current = getAt(form, path) ?? null;
      if (JSON.stringify(current) !== JSON.stringify(value)) ops.push({ op: 'set', path, value, old_value: current });
    }
    return dispatch(submitOps(ops));
  };
}
