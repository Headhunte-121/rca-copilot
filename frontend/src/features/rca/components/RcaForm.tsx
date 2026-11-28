import * as Dialog from '@radix-ui/react-dialog';
import { useAppDispatch, useAppSelector } from '../../../app/hooks';
import { keepMine, useNew } from '../../../app/thunks';
import { Button } from '../../../components/primitives';
import { AiSettingsDialog } from './AiSettingsDialog';
import { AuditDrawer } from './AuditDrawer';
import { Header } from './Header';
import { Section1, Section2 } from './Sections12';
import { Section3 } from './Section3';
import { Section4 } from './Section4';
import { Section5 } from './Section5';
import { SignoffBlock } from './SignoffBlock';

function ConflictDialog() {
  const dispatch = useAppDispatch();
  const conflict = useAppSelector((s) => s.ui.conflict);
  return (
    <Dialog.Root open={Boolean(conflict)}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-slate-900/40" />
        <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[min(92vw,420px)] -translate-x-1/2 -translate-y-1/2 rounded-xl bg-white p-5 shadow-xl">
          <Dialog.Title className="text-base font-semibold text-slate-900">Record updated elsewhere</Dialog.Title>
          <Dialog.Description className="mt-1 text-sm text-slate-700">{conflict?.message} Keep your edit, or use the newer values?</Dialog.Description>
          <div className="mt-4 flex justify-end gap-2">
            <Button onClick={() => dispatch(useNew())}>Use new</Button>
            <Button variant="primary" onClick={() => dispatch(keepMine())}>Keep mine</Button>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}

export function RcaForm() {
  return (
    <div className="flex h-full flex-col bg-white">
      <Header />
      <main className="flex-1 space-y-7 overflow-y-auto px-8 py-6 lg:px-12">
        <Section1 />
        <Section2 />
        <Section3 />
        <Section4 />
        <Section5 />
      </main>
      <SignoffBlock />
      <AuditDrawer />
      <AiSettingsDialog />
      <ConflictDialog />
    </div>
  );
}
