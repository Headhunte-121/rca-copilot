import * as Dialog from '@radix-ui/react-dialog';
import { AlertTriangle, Check, ChevronDown, ChevronRight, FileText, FlaskConical, Loader2, Mail, Paperclip, RotateCcw, Send, Square, Upload, User, XCircle, Zap } from 'lucide-react';
import { Fragment, useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import { useDropzone } from 'react-dropzone';
import { useAppDispatch, useAppSelector } from '../../../app/hooks';
import { cancelRun, newInvestigation, runChatAction, sendMessage, uploadFile, useSample } from '../../../app/thunks';
import type { ChatAction, DocumentCard } from '../../../api/types';
import { Button, cx, EvidencePopover } from '../../../components/primitives';
import { composerPrefilled } from '../../ui/uiSlice';
import type { Message, PendingUpload } from '../chatSlice';

const COLLAPSE_AT = 2000;
const ACCEPT = { 'application/pdf': ['.pdf'], 'message/rfc822': ['.eml'], 'text/plain': ['.txt'] };

/** Minimal **bold** rendering. Text only: AI output is never treated as HTML. */
export function RichText({ text }: { text: string }) {
  return (
    <>
      {text.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
        part.startsWith('**') && part.endsWith('**') ? <strong key={i}>{part.slice(2, -2)}</strong> : <Fragment key={i}>{part}</Fragment>,
      )}
    </>
  );
}

function formatSize(bytes: number): string {
  return bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

function CardShell({ icon, name, detail, badge, tone, children }: { icon: ReactNode; name: string; detail: string; badge: string; tone: 'ok' | 'busy' | 'bad'; children?: ReactNode }) {
  const toneClass = { ok: 'bg-green-100 text-green-900', busy: 'bg-slate-100 text-slate-800', bad: 'bg-red-100 text-red-900' }[tone];
  return (
    <div className={cx('w-full max-w-sm rounded-lg border bg-white p-2.5 text-left', tone === 'bad' ? 'border-red-300' : 'border-slate-200')}>
      <div className="flex items-start gap-2">
        <span className="mt-0.5 text-slate-600">{icon}</span>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-medium text-slate-900">{name}</p>
          <p className="truncate font-mono text-[11px] text-slate-600">{detail}</p>
        </div>
        <span className={cx('whitespace-nowrap rounded px-1.5 py-0.5 text-[11px] font-semibold', toneClass)}>{badge}</span>
      </div>
      {children}
    </div>
  );
}

const WARNING_TEXT = (w: string) => w.startsWith('ATTACHMENT_NOT_PARSED:') ? `Attachment not parsed: ${w.split(':')[1]}` : /^PAGE_(\d+)_UNREADABLE$/.test(w) ? `Page ${/\d+/.exec(w)?.[0]} could not be read` : w === 'AMBIGUOUS_DATE' ? 'A relative date could not be resolved' : w;

export function DocCard({ doc }: { doc: DocumentCard }) {
  const badges: Record<string, string> = { PARSED: 'Parsed (text layer)', PARSED_OCR: 'Parsed via OCR', FAILED: 'Failed', PARSING: 'Parsing', VALIDATING: 'Validating' };
  const badge = badges[doc.status] ?? doc.status;
  const icon = doc.source_type === 'EMAIL' ? <Mail size={16} aria-hidden /> : <FileText size={16} aria-hidden />;
  return (
    <CardShell icon={icon} name={doc.name} detail={`${formatSize(doc.size)} · ${doc.pages} page${doc.pages === 1 ? '' : 's'} · ${doc.sha256.slice(0, 10)}`} badge={badge} tone={doc.status === 'FAILED' ? 'bad' : 'ok'}>
      {doc.warnings?.length ? (
        <ul className="mt-1.5 space-y-0.5 text-[11px] text-amber-900">
          {doc.warnings.map((w) => <li key={w} className="flex items-center gap-1"><AlertTriangle size={11} aria-hidden /> {WARNING_TEXT(w)}</li>)}
        </ul>
      ) : null}
    </CardShell>
  );
}

function UploadCard({ upload }: { upload: PendingUpload }) {
  return (
    <CardShell icon={upload.status === 'Failed' ? <XCircle size={16} aria-hidden /> : <Loader2 size={16} className="animate-spin" aria-hidden />} name={upload.name} detail={formatSize(upload.size)} badge={upload.status} tone={upload.status === 'Failed' ? 'bad' : 'busy'}>
      {upload.error && <p className="mt-1.5 text-xs text-red-800">{upload.error}</p>}
    </CardShell>
  );
}

function UserBubble({ message }: { message: Message }) {
  const documents = useAppSelector((s) => s.chat.documents);
  const [expanded, setExpanded] = useState(false);
  const long = message.content.length > COLLAPSE_AT;
  return (
    <div className="flex flex-col items-end gap-1.5">
      {message.attachments?.map((id) => documents[id] && <DocCard key={id} doc={documents[id]} />)}
      {message.content.trim() && (
        long ? (
          <div className="w-full max-w-[85%] rounded-lg border border-indigo-200 bg-indigo-50 p-2.5 text-sm text-slate-900">
            <button type="button" aria-expanded={expanded} className="flex w-full items-center gap-1.5 font-medium" onClick={() => setExpanded(!expanded)}>
              {expanded ? <ChevronDown size={14} aria-hidden /> : <ChevronRight size={14} aria-hidden />}
              <FileText size={14} aria-hidden /> Pasted text ({message.content.length.toLocaleString()} characters)
            </button>
            {expanded && <p className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap text-xs">{message.content}</p>}
          </div>
        ) : (
          <div className="flex max-w-[90%] items-start gap-2.5">
            <p className="min-w-0 whitespace-pre-wrap rounded-xl bg-indigo-700 px-4 py-3 text-sm text-white">{message.content}</p>
            <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-slate-200 text-slate-700"><User size={15} aria-label="You" /></span>
          </div>
        )
      )}
    </div>
  );
}

function ActionButton({ messageId, action, index }: { messageId: string; action: ChatAction; index: number }) {
  const dispatch = useAppDispatch();
  const used = useAppSelector((s) => s.chat.usedActions.includes(`${messageId}:${index}`));
  const busy = useAppSelector((s) => s.chat.runState !== 'idle');
  // After a reload, an offer to re-evaluate is moot once nothing is stale any more.
  const moot = useAppSelector((s) => s.rca.form?.record.status === 'COMMITTED' || (action.type === 'regenerate' && !s.rca.form?.stale?.length));
  const primary = action.type === 'regenerate' || action.type === 'retry';
  return (
    <Button variant={primary ? 'primary' : 'secondary'} disabled={used || busy || moot} onClick={() => dispatch(runChatAction(messageId, action, index))}>
      {action.type === 'undo' && <RotateCcw size={12} aria-hidden />}
      {action.label}
    </Button>
  );
}

function AssistantBubble({ message }: { message: Message }) {
  const cites = message.citations ?? [];
  return (
    <div className="flex items-start gap-2.5">
      <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-700"><Check size={15} aria-label="AI" /></span>
      <div className="min-w-0 max-w-[90%] rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-900 shadow-sm">
        <p className="whitespace-pre-wrap"><RichText text={message.content} /></p>
        {cites.length > 0 && (
          <div className="mt-1.5 flex flex-wrap gap-1">
            {cites.map((c) => (
              <EvidencePopover key={c.chunk_id} evidence={[c]}>
                <button type="button" className="rounded border border-slate-300 bg-slate-50 px-1.5 py-0.5 font-mono text-[11px] text-slate-800 hover:bg-slate-100" aria-label={`Source ${c.chunk_id}`}>
                  {c.chunk_id?.split(':')[0]} · p{c.page}
                </button>
              </EvidencePopover>
            ))}
          </div>
        )}
        {message.warnings?.length ? (
          <ul className="mt-1.5 space-y-0.5 text-xs text-amber-900">
            {message.warnings.map((w) => <li key={w} className="flex items-start gap-1"><AlertTriangle size={12} className="mt-0.5 shrink-0" aria-hidden /> {w}</li>)}
          </ul>
        ) : null}
        {message.actions?.length ? (
          <div className="mt-2 flex flex-wrap gap-1.5">
            {message.actions.map((a, i) => <ActionButton key={i} messageId={message.id} action={a} index={i} />)}
          </div>
        ) : null}
      </div>
    </div>
  );
}

function Progress() {
  const progress = useAppSelector((s) => s.chat.progress);
  const state = useAppSelector((s) => s.chat.runState);
  if (state !== 'running' && state !== 'cancelling') return null;
  return (
    <div className="ml-10 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-800 shadow-sm" role="status">
      {progress.length === 0 && <p className="flex items-center gap-1.5"><Loader2 size={12} className="animate-spin" aria-hidden /> Starting…</p>}
      <ul className="space-y-0.5">
        {progress.map((p) => (
          <li key={p.node} className="flex items-center gap-1.5">
            {p.status === 'done' ? <Check size={12} className="text-green-800" aria-label="Done" /> : p.status === 'failed' ? <XCircle size={12} className="text-red-800" aria-label="Failed" /> : <Loader2 size={12} className="animate-spin" aria-label="In progress" />}
            {p.label}
          </li>
        ))}
      </ul>
      {state === 'cancelling' && <p className="mt-1 text-slate-600">Stopping after the current step…</p>}
    </div>
  );
}

function Welcome() {
  const dispatch = useAppDispatch();
  const busy = useAppSelector((s) => s.chat.runState !== 'idle');
  const chips = [
    { kind: 'memo', label: 'Use sample incident text' },
    { kind: 'pdf', label: 'Use sample OOS PDF' },
    { kind: 'email', label: 'Use sample email' },
  ] as const;
  return (
    <div className="flex items-start gap-2.5">
      <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-indigo-700"><Zap size={15} aria-hidden /></span>
      <div className="min-w-0 max-w-[90%] rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
        <p className="text-sm text-slate-800">
          Ready to investigate. Paste an incident memo or email, or upload a PDF. I'll extract the details, build the causal analysis and draft a CAPA plan for your review.
        </p>
        <div className="mt-3 flex flex-wrap gap-1.5">
          {chips.map((c) => <Button key={c.kind} disabled={busy} onClick={() => dispatch(useSample(c.kind))}>{c.label}</Button>)}
        </div>
      </div>
    </div>
  );
}

function Composer({ openFile }: { openFile: () => void }) {
  const dispatch = useAppDispatch();
  const runState = useAppSelector((s) => s.chat.runState);
  const committed = useAppSelector((s) => s.rca.form?.record.status === 'COMMITTED');
  const prefill = useAppSelector((s) => s.ui.composerDraft);
  const [text, setText] = useState('');
  const ref = useRef<HTMLTextAreaElement>(null);
  const active = runState === 'running' || runState === 'cancelling';

  useEffect(() => {
    if (prefill) {
      setText(prefill);
      dispatch(composerPrefilled(null));
      ref.current?.focus();
    }
  }, [prefill, dispatch]);

  const send = () => {
    if (!text.trim() || runState !== 'idle') return;
    dispatch(sendMessage({ message: text }));
    setText('');
  };
  const onKey = (e: KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  return (
    <div className="border-t border-slate-200 bg-white px-4 pb-3 pt-4">
      <div className="flex items-end gap-2 rounded-xl border-2 border-indigo-500 p-1.5">
        <Button variant="ghost" aria-label="Attach a file" disabled={runState !== 'idle' || committed} onClick={openFile}><Paperclip size={16} aria-hidden /></Button>
        <textarea
          ref={ref}
          rows={1}
          aria-label="Message to Copilot"
          placeholder={committed ? 'This record is committed and read-only.' : 'Paste an incident report or describe a change…'}
          className="max-h-40 min-h-9 flex-1 resize-y bg-transparent px-1 py-1 text-sm text-slate-900 outline-none placeholder:text-slate-500"
          disabled={active || committed}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={onKey}
        />
        {active ? (
          <Button variant="secondary" aria-label="Stop" disabled={runState === 'cancelling'} onClick={() => dispatch(cancelRun())}><Square size={14} aria-hidden /></Button>
        ) : (
          <Button variant="primary" aria-label="Send" disabled={!text.trim() || runState !== 'idle' || committed} onClick={send}><Send size={14} aria-hidden /></Button>
        )}
      </div>
      <p className="mt-2.5 text-center text-[10px] uppercase tracking-wider text-slate-500">
        AI-assisted · suggestions require QA review · Powered by LangGraph
      </p>
    </div>
  );
}

export function Copilot() {
  const dispatch = useAppDispatch();
  const messages = useAppSelector((s) => s.chat.messages);
  const uploads = useAppSelector((s) => s.chat.uploads);
  const pending = useAppSelector((s) => s.rca.form?.record.status === 'PENDING_INVESTIGATION');
  const runState = useAppSelector((s) => s.chat.runState);
  const progress = useAppSelector((s) => s.chat.progress);
  const committed = useAppSelector((s) => s.rca.form?.record.status === 'COMMITTED');
  const [confirmNew, setConfirmNew] = useState(false);
  const streamRef = useRef<HTMLDivElement>(null);

  const { getRootProps, getInputProps, isDragActive, open } = useDropzone({
    noClick: true,
    noKeyboard: true,
    multiple: false,
    accept: ACCEPT,
    disabled: runState !== 'idle' || committed,
    onDrop: (accepted, rejected) => {
      // Anything rejected by extension still goes to the server gate, which sniffs content and returns the reason.
      const file = accepted[0] ?? rejected[0]?.file;
      if (file) dispatch(uploadFile(file));
    },
  });

  useEffect(() => {
    const el = streamRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages.length, progress.length, uploads.length]);

  return (
    <aside {...getRootProps()} aria-label="RCA Copilot" className="relative flex h-full flex-col border-l border-slate-200 bg-slate-50">
      <input {...getInputProps()} aria-label="Upload a document" />
      <header className="flex items-center justify-between gap-2 border-b border-slate-200 bg-white px-6 py-5">
        <div className="min-w-0">
          <h2 className="flex items-center gap-2 text-lg font-semibold text-slate-900"><FlaskConical size={20} className="text-indigo-700" aria-hidden /> RCA Copilot</h2>
          <p className="mt-0.5 text-sm text-slate-600">Paste an incident report, drop a document, or ask for changes.</p>
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <Button variant="ghost" disabled={runState !== 'idle'} onClick={() => setConfirmNew(true)}>New investigation</Button>
          <span className={cx('h-2.5 w-2.5 rounded-full', pending ? 'bg-indigo-600' : 'bg-green-600')} aria-hidden />
        </div>
      </header>
      <div ref={streamRef} className="flex-1 space-y-4 overflow-y-auto p-5" aria-live="polite" aria-relevant="additions">
        {!messages.length && !uploads.length && <Welcome />}
        {messages.map((m) => (m.role === 'user' ? <UserBubble key={m.id} message={m} /> : <AssistantBubble key={m.id} message={m} />))}
        {uploads.map((u) => <div key={u.key} className="flex justify-end"><UploadCard upload={u} /></div>)}
        <Progress />
      </div>
      <Composer openFile={open} />
      {isDragActive && (
        <div className="absolute inset-0 z-30 flex flex-col items-center justify-center gap-2 border-2 border-dashed border-indigo-500 bg-indigo-50/95 text-indigo-900">
          <Upload size={28} aria-hidden />
          <p className="text-sm font-semibold">Drop to upload</p>
          <p className="text-xs">PDF, EML or TXT · up to 25 MB and 100 pages</p>
        </div>
      )}
      <Dialog.Root open={confirmNew} onOpenChange={setConfirmNew}>
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-40 bg-slate-900/40" />
          <Dialog.Content className="fixed left-1/2 top-1/2 z-50 w-[min(92vw,420px)] -translate-x-1/2 -translate-y-1/2 rounded-xl bg-white p-5 shadow-xl">
            <Dialog.Title className="text-base font-semibold text-slate-900">Start a new investigation?</Dialog.Title>
            <Dialog.Description className="mt-1 text-sm text-slate-700">
              {committed ? 'The committed record stays in the QMS ledger.' : 'This discards the current uncommitted draft and its conversation. The audit trail is kept.'}
            </Dialog.Description>
            <div className="mt-4 flex justify-end gap-2">
              <Button variant="ghost" onClick={() => setConfirmNew(false)}>Cancel</Button>
              <Button variant={committed ? 'primary' : 'danger'} onClick={() => { setConfirmNew(false); dispatch(newInvestigation()); }}>
                {committed ? 'Start new' : 'Discard and start new'}
              </Button>
            </div>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </aside>
  );
}
