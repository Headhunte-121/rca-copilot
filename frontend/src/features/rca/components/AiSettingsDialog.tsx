import * as Dialog from '@radix-ui/react-dialog';
import { KeyRound, Loader2 } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api } from '../../../api/client';
import type { AiSettings } from '../../../api/types';
import { useAppDispatch, useAppSelector } from '../../../app/hooks';
import { Button, cx, inputClass } from '../../../components/primitives';
import { aiSettingsToggled } from '../../ui/uiSlice';

const PLANS = [
  { value: 'free', title: 'Free plan', detail: "Uses the server's Groq key. Calls are paced to Groq's free limits, so a full analysis takes a minute or two." },
  { value: 'paid', title: 'Paid plan', detail: 'Uses your own Groq API key. No pacing, so analysis runs as fast as Groq allows.' },
] as const;

/** Free or paid Groq plan. The key goes to the server once and is never sent back, only its last four characters. */
export function AiSettingsDialog() {
  const dispatch = useAppDispatch();
  const open = useAppSelector((s) => s.ui.aiSettingsOpen);
  const isQp = useAppSelector((s) => s.session.user?.role === 'QP_APPROVER');
  const [current, setCurrent] = useState<AiSettings | null>(null);
  const [plan, setPlan] = useState<'free' | 'paid'>('free');
  const [key, setKey] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setKey('');
    setError(null);
    api<AiSettings>('/settings/ai')
      .then((s) => {
        setCurrent(s);
        setPlan(s.plan as 'free' | 'paid');
      })
      .catch((e) => setError(e instanceof Error ? e.message : 'Could not load the AI settings.'));
  }, [open]);

  const save = async (clearKey = false) => {
    setBusy(true);
    setError(null);
    try {
      const next = await api<AiSettings>('/settings/ai', { method: 'PUT', json: { plan: clearKey ? 'free' : plan, api_key: key.trim() || null, clear_key: clearKey } });
      setCurrent(next);
      setPlan(next.plan as 'free' | 'paid');
      setKey('');
      if (!clearKey) dispatch(aiSettingsToggled(false));
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not save the AI settings.');
    } finally {
      setBusy(false);
    }
  };

  const needsKey = plan === 'paid' && !current?.has_paid_key && !key.trim();

  return (
    <Dialog.Root open={open} onOpenChange={(v) => !busy && dispatch(aiSettingsToggled(v))}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-slate-900/40" />
        <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[min(92vw,480px)] -translate-x-1/2 -translate-y-1/2 rounded-xl bg-white p-5 shadow-xl">
          <Dialog.Title className="flex items-center gap-2 text-base font-semibold text-slate-900"><KeyRound size={16} aria-hidden /> AI plan</Dialog.Title>
          <Dialog.Description className="mt-1 text-xs text-slate-700">
            {isQp ? 'Choose how the app calls Groq. This applies to everyone using this server.' : 'Only a QP / QA Approver can change the AI plan.'}
          </Dialog.Description>
          {current?.provider === 'fake' && (
            <p className="mt-2 rounded border border-amber-300 bg-amber-50 px-2 py-1.5 text-xs text-amber-900">The server is running the offline demo AI, so this setting has no effect until it uses Groq.</p>
          )}

          <fieldset className="mt-3 space-y-2" disabled={!isQp || busy}>
            <legend className="sr-only">Plan</legend>
            {PLANS.map((p) => (
              <label key={p.value} className={cx('flex cursor-pointer gap-2.5 rounded-lg border p-3', plan === p.value ? 'border-indigo-500 bg-indigo-50/60' : 'border-slate-200')}>
                <input type="radio" name="ai-plan" className="mt-0.5" checked={plan === p.value} onChange={() => setPlan(p.value)} />
                <span>
                  <span className="block text-sm font-medium text-slate-900">{p.title}</span>
                  <span className="block text-xs text-slate-700">{p.detail}</span>
                </span>
              </label>
            ))}
          </fieldset>

          {plan === 'paid' && (
            <div className="mt-3">
              <label className="block text-xs font-medium text-slate-700">
                Groq API key
                <input
                  type="password"
                  autoComplete="off"
                  spellCheck={false}
                  disabled={!isQp || busy}
                  placeholder={current?.has_paid_key ? `Saved key ending ${current.key_hint}. Paste a new one to replace it.` : 'gsk_…'}
                  className={cx(inputClass, 'mt-1 font-mono')}
                  value={key}
                  onChange={(e) => setKey(e.target.value)}
                />
              </label>
              <p className="mt-1 text-[11px] text-slate-600">Kept in the server's memory only, until it restarts. Never saved to disk or shown again.</p>
              {current?.has_paid_key && isQp && (
                <button type="button" disabled={busy} className="mt-1 text-xs text-red-800 underline" onClick={() => save(true)}>Remove saved key and use the free plan</button>
              )}
            </div>
          )}

          {error && <p role="alert" className="mt-3 rounded border border-red-200 bg-red-50 px-2 py-1.5 text-xs text-red-800">{error}</p>}

          <div className="mt-4 flex justify-end gap-2">
            <Button variant="ghost" disabled={busy} onClick={() => dispatch(aiSettingsToggled(false))}>{isQp ? 'Cancel' : 'Close'}</Button>
            {isQp && (
              <Button variant="primary" disabled={busy || needsKey} onClick={() => save()}>
                {busy && <Loader2 size={13} className="animate-spin" aria-hidden />}
                {busy ? 'Checking…' : 'Save'}
              </Button>
            )}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
