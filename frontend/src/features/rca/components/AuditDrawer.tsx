import * as Dialog from '@radix-ui/react-dialog';
import { CheckCircle2, X, XCircle } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';
import { api } from '../../../api/client';
import { useAppDispatch, useAppSelector } from '../../../app/hooks';
import { Button, inputClass } from '../../../components/primitives';
import { auditToggled } from '../../ui/uiSlice';

type Row = { seq: number; recorded_at: string; actor_type: string; actor_id: string | null; action: string; field_path: string | null; old_value: string | null; new_value: string | null };
type Verify = { valid: boolean; first_broken_seq: number | null; rows: number };

function short(value: string | null): string {
  if (value === null) return '—';
  return value.length > 70 ? `${value.slice(0, 67)}…` : value;
}

export function AuditDrawer() {
  const dispatch = useAppDispatch();
  const open = useAppSelector((s) => s.ui.auditOpen);
  const threadId = useAppSelector((s) => s.session.threadId);
  const version = useAppSelector((s) => s.rca.version);
  const [rows, setRows] = useState<Row[]>([]);
  const [verify, setVerify] = useState<Verify | null>(null);
  const [actor, setActor] = useState('');
  const [field, setField] = useState('');

  useEffect(() => {
    if (!open || !threadId) return;
    api<{ rows: Row[] }>(`/sessions/${threadId}/audit?limit=500`).then((r) => setRows(r.rows));
    api<Verify>(`/sessions/${threadId}/audit/verify`).then(setVerify);
  }, [open, threadId, version]);

  const actors = useMemo(() => Array.from(new Set(rows.map((r) => r.actor_type))), [rows]);
  const shown = rows.filter((r) => (!actor || r.actor_type === actor) && (!field || (r.field_path ?? '').toLowerCase().includes(field.toLowerCase())));

  return (
    <Dialog.Root open={open} onOpenChange={(v) => dispatch(auditToggled(v))}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-slate-900/30" />
        <Dialog.Content className="fixed inset-y-0 right-0 z-50 flex w-[min(96vw,720px)] flex-col bg-white shadow-xl">
          <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
            <div>
              <Dialog.Title className="text-base font-semibold text-slate-900">Record activity</Dialog.Title>
              <Dialog.Description className="mt-0.5 text-xs">
                {verify === null ? 'Checking…' : verify.valid ? (
                  <span className="inline-flex items-center gap-1 text-green-800"><CheckCircle2 size={12} aria-hidden /> Hash chain verified ({verify.rows} rows)</span>
                ) : (
                  <span className="inline-flex items-center gap-1 font-medium text-red-800"><XCircle size={12} aria-hidden /> Hash chain broken at row {verify.first_broken_seq}</span>
                )}
              </Dialog.Description>
            </div>
            <Dialog.Close asChild><Button variant="ghost" aria-label="Close"><X size={15} aria-hidden /></Button></Dialog.Close>
          </div>
          <div className="flex gap-2 border-b border-slate-100 px-4 py-2">
            <select aria-label="Filter by actor" className={`${inputClass} w-44`} value={actor} onChange={(e) => setActor(e.target.value)}>
              <option value="">All actors</option>
              {actors.map((a) => <option key={a}>{a}</option>)}
            </select>
            <input aria-label="Filter by field" placeholder="Filter by field" className={inputClass} value={field} onChange={(e) => setField(e.target.value)} />
          </div>
          <div className="flex-1 overflow-auto px-4 pb-4">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-white text-[11px] uppercase tracking-wide text-slate-600">
                <tr><th className="py-2 font-medium">Time (UTC)</th><th className="font-medium">Actor</th><th className="font-medium">Action</th><th className="font-medium">Field</th><th className="font-medium">Old → New</th></tr>
              </thead>
              <tbody>
                {shown.map((r) => (
                  <tr key={r.seq} className="border-t border-slate-100 align-top text-slate-800">
                    <td className="whitespace-nowrap py-1.5 pr-2 font-mono text-[11px]">{r.recorded_at.slice(5, 19).replace('T', ' ')}</td>
                    <td className="pr-2">{r.actor_type}</td>
                    <td className="pr-2">{r.action}</td>
                    <td className="break-all pr-2 font-mono text-[11px]">{r.field_path ?? '—'}</td>
                    <td className="break-words">{short(r.old_value)} → {short(r.new_value)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
