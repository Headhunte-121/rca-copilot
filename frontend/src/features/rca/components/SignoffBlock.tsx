import * as Dialog from '@radix-ui/react-dialog';
import * as Popover from '@radix-ui/react-popover';
import { Check, Copy, Lock, Loader2, ShieldCheck } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { ApiError, api } from '../../../api/client';
import { useAppDispatch, useAppSelector } from '../../../app/hooks';
import { commitRecord, resync } from '../../../app/thunks';
import { Button, inputClass, scrollToPath } from '../../../components/primitives';
import { formatUtcTime } from '../labels';
import { selectOpenHighGaps, selectReadiness } from '../selectors';

function Manifestation() {
  const signoff = useAppSelector((s) => s.rca.form?.review?.signoff);
  const [copied, setCopied] = useState(false);
  if (!signoff) return null;
  const copy = async () => {
    await navigator.clipboard?.writeText(signoff.record_hash);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };
  return (
    <div className="rounded-lg border border-indigo-300 bg-indigo-50 p-3 text-sm text-slate-900">
      <p className="flex items-center gap-1.5 font-semibold text-indigo-900"><ShieldCheck size={15} aria-hidden /> Signed and committed · {signoff.ledger_id}</p>
      <dl className="mt-1.5 grid gap-x-4 gap-y-0.5 text-xs sm:grid-cols-2">
        <div><dt className="inline font-medium">Signed by: </dt><dd className="inline">{signoff.printed_name}{signoff.license_id ? ` (${signoff.license_id})` : ''}</dd></div>
        <div><dt className="inline font-medium">Date / time: </dt><dd className="inline">{signoff.signed_at.slice(0, 10)} {formatUtcTime(signoff.signed_at)}</dd></div>
        <div className="sm:col-span-2"><dt className="inline font-medium">Meaning: </dt><dd className="inline">{signoff.meaning}</dd></div>
        <div className="sm:col-span-2">
          <dt className="inline font-medium">Record hash: </dt>
          <dd className="inline font-mono">{signoff.record_hash.slice(0, 16)}…</dd>
          <button type="button" aria-label="Copy record hash" className="ml-1.5 inline-flex items-center gap-1 text-indigo-800" onClick={copy}>
            {copied ? <Check size={12} aria-hidden /> : <Copy size={12} aria-hidden />} {copied ? 'Copied' : 'Copy'}
          </button>
        </div>
      </dl>
    </div>
  );
}

export function SignoffBlock() {
  const dispatch = useAppDispatch();
  const form = useAppSelector((s) => s.rca.form);
  const user = useAppSelector((s) => s.session.user);
  const failures = useAppSelector(selectReadiness);
  const openHigh = useAppSelector(selectOpenHighGaps);
  const running = useAppSelector((s) => s.chat.runState === 'running');
  const [open, setOpen] = useState(false);
  const [meanings, setMeanings] = useState<string[]>([]);
  const [meaning, setMeaning] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const idempotencyKey = useRef('');

  useEffect(() => {
    api<{ meanings: string[] }>('/signature-meanings').then((r) => setMeanings(r.meanings)).catch(() => undefined);
  }, []);

  if (!form) return null;
  if (form.record.status === 'COMMITTED') {
    return <footer className="sticky bottom-0 z-20 border-t border-slate-200 bg-white px-8 py-3 lg:px-12"><Manifestation /></footer>;
  }
  if (form.record.status === 'PENDING_INVESTIGATION' && !form.s3?.five_whys?.length) return null; // nothing to sign yet

  const isQp = user?.role === 'QP_APPROVER';
  const remaining = failures.length;
  const canCommit = remaining === 0 && isQp && !running;

  const openModal = () => {
    idempotencyKey.current = crypto.randomUUID(); // one key per signing attempt, so a double-click makes one record
    setPassword('');
    setMeaning('');
    setError(null);
    setOpen(true);
  };

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      await dispatch(commitRecord(password, meaning, idempotencyKey.current));
      setOpen(false);
    } catch (e) {
      if (e instanceof ApiError && e.body.gate_failures) {
        setError(e.body.gate_failures.map((g: { message: string }) => g.message).join(' '));
        await dispatch(resync());
      } else {
        setError(e instanceof Error ? e.message : 'The record could not be committed.');
      }
      idempotencyKey.current = crypto.randomUUID();
    } finally {
      setBusy(false);
      setPassword('');
    }
  };

  return (
    <footer className="sticky bottom-0 z-20 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-white px-8 py-3 lg:px-12">
      <div className="min-w-0 text-xs text-slate-700">
        <p className="font-medium text-slate-900">{user?.display_name} · Qualified Person / QA Approver{user?.license_id ? ` · ${user.license_id}` : ''}</p>
        <p>{isQp ? 'Signature requires re-authentication. The AI cannot sign or commit.' : 'Signing requires the QP / QA Approver role.'}</p>
        {openHigh.length > 0 && (
          <button type="button" className="mt-0.5 font-medium text-amber-900 underline" onClick={() => scrollToPath(`s4.evidence_gaps[${openHigh[0].id}]`)}>
            {openHigh.length} high-priority evidence gap{openHigh.length > 1 ? 's' : ''} still open
          </button>
        )}
      </div>
      {remaining > 0 ? (
        <Popover.Root>
          <Popover.Trigger asChild>
            <Button aria-label={`${remaining} checks remaining. Show which.`}>
              <Lock size={13} aria-hidden /> {remaining} check{remaining > 1 ? 's' : ''} remaining
            </Button>
          </Popover.Trigger>
          <Popover.Portal>
            <Popover.Content side="top" align="end" sideOffset={6} className="z-50 w-80 rounded-lg border border-slate-200 bg-white p-3 shadow-lg">
              <p className="mb-2 text-xs font-semibold text-slate-900">Before this record can be committed:</p>
              <ul className="max-h-72 space-y-1.5 overflow-auto text-xs">
                {failures.map((f, i) => (
                  <li key={i} className="flex items-start justify-between gap-2 text-slate-800">
                    <span>{f.message}</span>
                    <button type="button" className="shrink-0 text-indigo-800 underline" onClick={() => scrollToPath(f.path)}>Go to</button>
                  </li>
                ))}
              </ul>
            </Popover.Content>
          </Popover.Portal>
        </Popover.Root>
      ) : (
        <Button variant="primary" disabled={!canCommit} onClick={openModal}>
          <ShieldCheck size={14} aria-hidden /> Sign & commit to QMS ledger
        </Button>
      )}

      <Dialog.Root open={open} onOpenChange={(v) => !busy && setOpen(v)}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-40 bg-slate-900/40" />
          <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[min(92vw,460px)] -translate-x-1/2 -translate-y-1/2 rounded-xl bg-white p-5 shadow-xl">
            <Dialog.Title className="text-base font-semibold text-slate-900">Electronic signature</Dialog.Title>
            <Dialog.Description className="mt-1 text-xs text-slate-700">
              I attest that I have reviewed the investigation record. The server records my identity, the meaning below and the UTC time, bound to a hash of this record.
            </Dialog.Description>
            {openHigh.length > 0 && (
              <p role="status" className="mt-3 rounded border border-amber-300 bg-amber-50 px-2 py-1.5 text-xs text-amber-900">
                {openHigh.length} high-priority evidence gap{openHigh.length > 1 ? 's are' : ' is'} still open. Signing records {openHigh.length > 1 ? 'them' : 'it'} as open on this record.
              </p>
            )}
            <div className="mt-3 space-y-3">
              <label className="block text-xs font-medium text-slate-700">
                User ID
                <input readOnly className={`${inputClass} mt-1 bg-slate-50`} value={user?.email ?? ''} />
              </label>
              <label className="block text-xs font-medium text-slate-700">
                Password
                <input type="password" autoComplete="current-password" autoFocus className={`${inputClass} mt-1`} value={password} onChange={(e) => setPassword(e.target.value)} />
              </label>
              <label className="block text-xs font-medium text-slate-700">
                Meaning of signature
                <select className={`${inputClass} mt-1`} value={meaning} onChange={(e) => setMeaning(e.target.value)}>
                  <option value="">Select…</option>
                  {meanings.map((m) => <option key={m}>{m}</option>)}
                </select>
              </label>
              {error && <p role="alert" className="rounded border border-red-200 bg-red-50 px-2 py-1.5 text-xs text-red-800">{error}</p>}
            </div>
            <div className="mt-4 flex justify-end gap-2">
              <Button variant="ghost" disabled={busy} onClick={() => setOpen(false)}>Cancel</Button>
              <Button variant="primary" disabled={busy || !password || !meaning} onClick={submit}>
                {busy ? <Loader2 size={13} className="animate-spin" aria-hidden /> : <ShieldCheck size={13} aria-hidden />}
                {busy ? 'Committing…' : 'Sign & commit'}
              </Button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </footer>
  );
}
