import { Check, ChevronDown, ChevronRight, MessageSquare, Pencil, Plus, Shield, Trash2, Wrench, Zap } from 'lucide-react';
import { Fragment, useState } from 'react';
import { useAppDispatch, useAppSelector } from '../../../app/hooks';
import { review, submitOps } from '../../../app/thunks';
import type { CapaItem } from '../../../api/types';
import { Button, cx, inputClass, MetaIndicators, scrollToPath } from '../../../components/primitives';
import { composerPrefilled } from '../../ui/uiSlice';
import { DEPT_LABELS, formatDate, pathLabel } from '../labels';
import { selectCapaSummary, selectForm, selectIsCommitted, selectMeta, selectS5 } from '../selectors';
import { Placeholder, SectionCard, StaleChip, usePulse } from './common';

function nextCapaId(items: CapaItem[]): string {
  const used = items.map((c) => Number(/^capa_(\d+)$/.exec(c.id)?.[1] ?? 0));
  return `capa_${Math.max(0, ...used) + 1}`;
}

function previewDate(offset: number): string {
  const d = new Date();
  d.setUTCDate(d.getUTCDate() + offset);
  return formatDate(d.toISOString());
}

const TYPES = {
  CORRECTION: { label: 'Correction', title: 'Correction: fixes this instance, not the cause', Icon: Wrench, tone: 'border-slate-300 bg-slate-100 text-slate-800' },
  CA: { label: 'CA', title: 'Corrective action: eliminates the cause, prevents recurrence', Icon: Zap, tone: 'border-amber-300 bg-amber-50 text-amber-900' },
  PA: { label: 'PA', title: 'Preventive action: eliminates a potential cause, prevents occurrence', Icon: Shield, tone: 'border-indigo-300 bg-indigo-50 text-indigo-900' },
};

function TypeBadge({ type }: { type: keyof typeof TYPES }) {
  const { label, title, Icon, tone } = TYPES[type];
  return (
    <span className={cx('inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[11px] font-semibold', tone)} title={title}>
      <Icon size={11} aria-hidden /> {label}
    </span>
  );
}

/** What to store for the effectiveness check: nothing on a correction, or when no method was written. */
function checkToSave(d: Partial<CapaItem>): CapaItem['effectiveness_check'] {
  const check = d.effectiveness_check;
  if (d.type === 'CORRECTION' || !check?.method?.trim()) return null;
  return { method: check.method.trim(), expected_change: check.expected_change?.trim() || null, due_offset_days: check.due_offset_days ?? d.due_offset_days ?? 0 };
}

function CapaEditor({ initial, onSave, onCancel }: { initial: Partial<CapaItem>; onSave: (c: Partial<CapaItem>) => void; onCancel: () => void }) {
  const [d, setD] = useState<Partial<CapaItem>>(initial);
  const ok = d.action?.trim() && d.rationale?.trim() && d.owner_dept && d.due_offset_days !== undefined && !Number.isNaN(d.due_offset_days);
  const check: Partial<NonNullable<CapaItem['effectiveness_check']>> = d.effectiveness_check ?? {};
  const setCheck = (patch: typeof check) => setD({ ...d, effectiveness_check: { ...check, ...patch } as CapaItem['effectiveness_check'] });
  return (
    <div className="grid gap-2 rounded-md bg-slate-50 p-3 sm:grid-cols-2">
      <select aria-label="Type" className={inputClass} value={d.type} onChange={(e) => setD({ ...d, type: e.target.value as CapaItem['type'] })}>
        <option value="CORRECTION">Correction — fixes this instance</option>
        <option value="CA">CA — Corrective, removes the cause</option>
        <option value="PA">PA — Preventive, removes a potential cause</option>
      </select>
      <select aria-label="Owner department" className={inputClass} value={d.owner_dept} onChange={(e) => setD({ ...d, owner_dept: e.target.value as CapaItem['owner_dept'] })}>
        {Object.entries(DEPT_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
      </select>
      <textarea aria-label="Action" rows={2} placeholder="Action" className={cx(inputClass, 'sm:col-span-2')} value={d.action ?? ''} onChange={(e) => setD({ ...d, action: e.target.value })} />
      <textarea aria-label="Rationale" rows={2} placeholder="Rationale" className={cx(inputClass, 'sm:col-span-2')} value={d.rationale ?? ''} onChange={(e) => setD({ ...d, rationale: e.target.value })} />
      {d.type !== 'CORRECTION' && (
        <>
          <input aria-label="Expected change" placeholder="Expected change if the cause is removed" className={cx(inputClass, 'sm:col-span-2')} value={check.expected_change ?? ''} onChange={(e) => setCheck({ expected_change: e.target.value })} />
          <input aria-label="Effectiveness method" placeholder="How effectiveness will be measured" className={inputClass} value={check.method ?? ''} onChange={(e) => setCheck({ method: e.target.value })} />
          <label className="flex items-center gap-2 text-xs text-slate-700">
            Review within
            <input type="number" min="0" aria-label="Effectiveness review days" className={cx(inputClass, 'w-20')} value={check.due_offset_days ?? ''} onChange={(e) => setCheck({ due_offset_days: Number(e.target.value) })} />
            days
          </label>
        </>
      )}
      <label className="flex items-center gap-2 text-xs text-slate-700">
        Within
        <input type="number" min="0" aria-label="Days after approval" className={cx(inputClass, 'w-20')} value={d.due_offset_days ?? ''} onChange={(e) => setD({ ...d, due_offset_days: Number(e.target.value) })} />
        days of approval
      </label>
      <div className="flex justify-end gap-2">
        <Button variant="ghost" onClick={onCancel}>Cancel</Button>
        <Button variant="primary" disabled={!ok} onClick={() => onSave(d)}>Save</Button>
      </div>
    </div>
  );
}

function CapaRow({ item, all }: { item: CapaItem; all: CapaItem[] }) {
  const dispatch = useAppDispatch();
  const path = `s5.capa[${item.id}]`;
  const meta = useAppSelector(selectMeta)[path];
  const form = useAppSelector(selectForm);
  const committed = useAppSelector(selectIsCommitted);
  const stale = useAppSelector((s) => s.rca.form?.stale?.includes(path));
  const pulse = usePulse(path);
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const verified = meta?.status === 'CONFIRMED';

  const save = async (d: Partial<CapaItem>) => {
    const fields = ['type', 'action', 'owner_dept', 'due_offset_days', 'rationale'] as const;
    const ops = fields
      .filter((f) => d[f] !== item[f])
      .map((f) => ({ op: 'set' as const, path: `${path}.${f}`, value: d[f], old_value: item[f] }));
    const check = checkToSave(d);
    if (JSON.stringify(check) !== JSON.stringify(item.effectiveness_check ?? null)) {
      ops.push({ op: 'set' as const, path: `${path}.effectiveness_check`, value: check as never, old_value: (item.effectiveness_check ?? null) as never });
    }
    if (await dispatch(submitOps(ops))) setEditing(false);
  };

  return (
    <Fragment>
      <tr data-path={path} className={cx('border-t border-slate-200 align-top', stale && 'bg-amber-50/50', pulse)}>
        <td className="py-2 pl-1 pr-2">
          <button type="button" aria-expanded={open} aria-label="Show details" className="mr-1 text-slate-600" onClick={() => setOpen(!open)}>
            {open ? <ChevronDown size={14} aria-hidden /> : <ChevronRight size={14} aria-hidden />}
          </button>
          <TypeBadge type={item.type} />
        </td>
        <td className="py-2 pr-3 text-sm text-slate-900">{item.action}</td>
        <td className="py-2 pr-3 text-xs text-slate-800">{DEPT_LABELS[item.owner_dept] ?? item.owner_dept}</td>
        <td className="py-2 pr-3 text-xs text-slate-800">
          {item.due_date ? (
            <span className="font-medium">{formatDate(item.due_date)}</span>
          ) : (
            <>
              Within {item.due_offset_days} days of approval
              <span className="block text-slate-600">about {previewDate(item.due_offset_days)}</span>
            </>
          )}
        </td>
        <td className="py-2 pr-3 text-xs text-slate-700">{item.rationale}</td>
        <td className="py-2 pr-1">
          <div className="flex flex-col items-start gap-1">
            <MetaIndicators meta={meta} />
            <StaleChip path={path} />
            {!committed && !editing && (
              <div className="flex gap-0.5">
                {!verified && (
                  <Button aria-label={`Confirm action: ${item.action}`} onClick={() => dispatch(review(path, 'CONFIRM'))}>
                    <Check size={12} aria-hidden /> Confirm
                  </Button>
                )}
                <Button variant="ghost" aria-label="Edit action" onClick={() => setEditing(true)}><Pencil size={12} aria-hidden /></Button>
                <Button variant="ghost" aria-label="Remove action" onClick={() => dispatch(submitOps([{ op: 'remove', path, old_value: item }]))}><Trash2 size={12} aria-hidden /></Button>
                <Button variant="ghost" aria-label="Ask Copilot about this action" onClick={() => dispatch(composerPrefilled(`For the ${item.type} "${item.action.slice(0, 50)}": `))}><MessageSquare size={12} aria-hidden /></Button>
              </div>
            )}
          </div>
        </td>
      </tr>
      {open && (
        <tr>
          <td colSpan={6} className="bg-slate-50 px-3 py-2 text-xs text-slate-800">
            <p>
              <span className="font-medium">Addresses:</span>{' '}
              {item.addresses?.length ? item.addresses.map((a) => (
                <button key={a} type="button" className="mr-1.5 text-indigo-800 underline" onClick={() => scrollToPath(a)}>{pathLabel(a, form)}</button>
              )) : 'Not linked'}
            </p>
            {item.effectiveness_check && (
              <p className="mt-1">
                <span className="font-medium">Effectiveness check:</span> {item.effectiveness_check.method} (review within {item.effectiveness_check.due_offset_days} days)
                {item.effectiveness_check.expected_change && <span className="block">Expected change: {item.effectiveness_check.expected_change}</span>}
              </p>
            )}
          </td>
        </tr>
      )}
      {editing && (
        <tr>
          <td colSpan={6} className="pb-2"><CapaEditor initial={item} onSave={save} onCancel={() => setEditing(false)} /></td>
        </tr>
      )}
    </Fragment>
  );
}

export function Section5() {
  const dispatch = useAppDispatch();
  const s5 = useAppSelector(selectS5);
  const summary = useAppSelector(selectCapaSummary);
  const committed = useAppSelector(selectIsCommitted);
  const [adding, setAdding] = useState(false);
  if (!s5) return null;
  const items = s5.capa ?? [];

  const add = async (d: Partial<CapaItem>) => {
    const value = { id: nextCapaId(items), type: d.type, action: d.action, owner_dept: d.owner_dept, due_offset_days: d.due_offset_days, rationale: d.rationale, due_date: null, addresses: [], status: 'PLANNED', effectiveness_check: checkToSave(d) };
    if (await dispatch(submitOps([{ op: 'add', path: 's5.capa', value }]))) setAdding(false);
  };

  const strip = items.length ? (
    <span className="text-xs text-slate-700">{summary.corrections} correction{summary.corrections === 1 ? '' : 's'} · {summary.ca} CA · {summary.pa} PA · {summary.unverified} unverified</span>
  ) : null;

  return (
    <SectionCard
      id="s5"
      number={5}
      title="CAPA Plan"
      stages={['capa']}
      hasContent={items.length > 0}
      editable={false}
      actions={strip}
      preview={<Placeholder label="Corrections, corrective & preventive actions" text="AI will draft CAPA actions once a root cause is suggested…" wide />}
    >
      <div className="overflow-x-auto" data-path="s5.capa">
        <table className="w-full min-w-[720px] text-left">
          <thead>
            <tr className="text-[11px] uppercase tracking-wide text-slate-600">
              <th className="pb-1.5 pl-1 font-medium">Type</th>
              <th className="pb-1.5 font-medium">Action</th>
              <th className="pb-1.5 font-medium">Owner dept</th>
              <th className="pb-1.5 font-medium">Target</th>
              <th className="pb-1.5 font-medium">Rationale</th>
              <th className="pb-1.5 font-medium">Review state</th>
            </tr>
          </thead>
          <tbody>{items.map((c) => <CapaRow key={c.id} item={c} all={items} />)}</tbody>
        </table>
      </div>
      {!committed && items.length > 0 && (
        <div className="mt-3">
          {adding ? (
            <CapaEditor initial={{ type: 'PA', owner_dept: 'QA', action: '', rationale: '', due_offset_days: 30 }} onSave={add} onCancel={() => setAdding(false)} />
          ) : (
            <div className="flex flex-wrap items-center gap-2">
              <Button onClick={() => dispatch(composerPrefilled('Add a CAPA action to '))}>
                <MessageSquare size={12} aria-hidden /> Ask Copilot to add…
              </Button>
              <Button variant="ghost" onClick={() => setAdding(true)}><Plus size={12} aria-hidden /> Add action</Button>
            </div>
          )}
        </div>
      )}
    </SectionCard>
  );
}
