import { useState, type FormEvent } from 'react';
import { useAppDispatch } from '../../app/hooks';
import { login } from '../../app/thunks';
import { Button, inputClass } from '../../components/primitives';

export function LoginScreen() {
  const dispatch = useAppDispatch();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await dispatch(login(email, password));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-in failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="flex h-full items-center justify-center bg-slate-100 p-4">
      <form onSubmit={submit} className="w-full max-w-sm rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h1 className="text-base font-semibold text-slate-900">RCA Copilot</h1>
        <p className="mt-0.5 text-xs text-slate-600">Sign in with a seeded demo user.</p>
        <label className="mt-4 block text-xs font-medium text-slate-700">
          Email
          <input type="email" autoComplete="username" required autoFocus className={`${inputClass} mt-1`} value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
        <label className="mt-3 block text-xs font-medium text-slate-700">
          Password
          <input type="password" autoComplete="current-password" required className={`${inputClass} mt-1`} value={password} onChange={(e) => setPassword(e.target.value)} />
        </label>
        {error && <p role="alert" className="mt-3 rounded border border-red-200 bg-red-50 px-2 py-1.5 text-xs text-red-800">{error}</p>}
        <Button type="submit" variant="primary" disabled={busy} className="mt-4 w-full justify-center py-2">{busy ? 'Signing in…' : 'Sign in'}</Button>
      </form>
    </main>
  );
}
