import { useEffect } from 'react';
import { useAppDispatch, useAppSelector } from './app/hooks';
import { boot } from './app/thunks';
import { cx } from './components/primitives';
import { Copilot } from './features/copilot/components/Copilot';
import { RcaForm } from './features/rca/components/RcaForm';
import { LoginScreen } from './features/session/LoginScreen';
import { mobilePaneChanged } from './features/ui/uiSlice';

export default function App() {
  const dispatch = useAppDispatch();
  const status = useAppSelector((s) => s.session.status);
  const error = useAppSelector((s) => s.session.error);
  const announcement = useAppSelector((s) => s.ui.announcement);
  const pane = useAppSelector((s) => s.ui.mobilePane);

  useEffect(() => {
    dispatch(boot());
  }, [dispatch]);

  if (status === 'booting') return <p className="p-6 text-sm text-slate-600">Loading…</p>;
  if (status === 'signedOut') return <LoginScreen />;
  if (status === 'error') return <p role="alert" className="p-6 text-sm text-red-800">{error}</p>;

  return (
    <div className="flex h-full flex-col">
      <div role="tablist" aria-label="Panes" className="flex border-b border-slate-200 bg-white lg:hidden">
        {(['form', 'copilot'] as const).map((p) => (
          <button key={p} role="tab" type="button" aria-selected={pane === p} onClick={() => dispatch(mobilePaneChanged(p))} className={cx('flex-1 py-2 text-sm font-medium', pane === p ? 'border-b-2 border-indigo-700 text-indigo-900' : 'text-slate-600')}>
            {p === 'form' ? 'RCA record' : 'Copilot'}
          </button>
        ))}
      </div>
      <div className="flex min-h-0 flex-1 overflow-x-auto">
        <div className={cx('min-h-0 w-full min-w-0 lg:block lg:w-[60%] lg:min-w-[600px]', pane === 'form' ? 'block' : 'hidden')}>
          <RcaForm />
        </div>
        <div className={cx('min-h-0 w-full min-w-0 lg:block lg:w-[40%] lg:min-w-[380px]', pane === 'copilot' ? 'block' : 'hidden')}>
          <Copilot />
        </div>
      </div>
      <div className="sr-only" aria-live="polite">{announcement}</div>
    </div>
  );
}
