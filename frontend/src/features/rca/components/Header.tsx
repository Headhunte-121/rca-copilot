import { CloudOff, History, KeyRound, LogOut, MoreVertical } from 'lucide-react';
import * as Popover from '@radix-ui/react-popover';
import { useAppDispatch, useAppSelector } from '../../../app/hooks';
import { logout } from '../../../app/thunks';
import { Button, Pill } from '../../../components/primitives';
import { aiSettingsToggled, auditToggled } from '../../ui/uiSlice';
import { formatUtcTime } from '../labels';

const STATUS = {
  PENDING_INVESTIGATION: { label: 'Pending Investigation', tone: 'amber', dot: '' },
  READY_FOR_REVIEW: { label: 'Ready for QA Review', tone: 'green', dot: 'bg-green-600' },
  COMMITTED: { label: 'Committed to QMS Ledger', tone: 'indigo', dot: 'bg-indigo-600' },
} as const;

export function Header() {
  const dispatch = useAppDispatch();
  const record = useAppSelector((s) => s.rca.form?.record);
  const sync = useAppSelector((s) => s.rca.syncStatus);
  const running = useAppSelector((s) => s.chat.runState === 'running');
  const user = useAppSelector((s) => s.session.user);
  if (!record) return null;
  const status = STATUS[record.status as keyof typeof STATUS];

  return (
    <header className="mx-8 flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-5 pt-7 lg:mx-12">
      <div className="min-w-0">
        <h1 className="text-3xl font-bold tracking-tight text-slate-900">Root Cause Analysis & CAPA</h1>
        <p className="mt-1 text-base text-slate-600">API Manufacturing QA Module</p>
        {record.ledger_id && <p className="mt-1 font-mono text-xs font-semibold text-indigo-800">{record.ledger_id}</p>}
      </div>
      <div className="flex items-start gap-1">
        <div className="text-right">
          <Pill tone={status.tone} className="px-3.5 py-1.5 text-sm font-medium">
            {status.dot && <span className={`h-1.5 w-1.5 rounded-full ${status.dot}`} aria-hidden />}
            {status.label}
          </Pill>
          <p className="mt-1.5 text-[11px] text-slate-500" aria-live="off">
            {sync === 'offline' ? (
              <span className="inline-flex items-center gap-1 text-red-800">
                <CloudOff size={11} aria-hidden /> Offline — retrying
              </span>
            ) : sync === 'saving' || running ? (
              'Saving…'
            ) : record.committed_at ? (
              `Committed · ${formatUtcTime(record.committed_at)}`
            ) : record.last_saved_at ? (
              `Draft saved · ${formatUtcTime(record.last_saved_at)}`
            ) : null}
          </p>
        </div>
        <Popover.Root>
          <Popover.Trigger asChild>
            <Button variant="ghost" aria-label="More options">
              <MoreVertical size={15} aria-hidden />
            </Button>
          </Popover.Trigger>
          <Popover.Portal>
            <Popover.Content align="end" sideOffset={4} className="z-50 w-52 rounded-lg border border-slate-200 bg-white p-1 text-sm shadow-lg">
              <button type="button" className="flex w-full items-center gap-2 rounded px-2 py-1.5 text-left hover:bg-slate-100" onClick={() => dispatch(auditToggled(true))}>
                <History size={14} aria-hidden /> View audit trail
              </button>
              <button type="button" className="flex w-full items-center gap-2 rounded px-2 py-1.5 text-left hover:bg-slate-100" onClick={() => dispatch(aiSettingsToggled(true))}>
                <KeyRound size={14} aria-hidden /> AI plan: free or paid
              </button>
              <button type="button" className="flex w-full items-center gap-2 rounded px-2 py-1.5 text-left hover:bg-slate-100" onClick={() => dispatch(logout())}>
                <LogOut size={14} aria-hidden /> Sign out {user?.display_name}
              </button>
            </Popover.Content>
          </Popover.Portal>
        </Popover.Root>
      </div>
    </header>
  );
}
