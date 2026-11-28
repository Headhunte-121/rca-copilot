import { api, ApiError, authHeaders, API_BASE, getStoredThread, getToken, setStoredThread, setToken } from '../api/client';
import type { ChatAction, CommitResponse, DocumentCard, PatchEvent, PatchOp, RCAFormState, SessionView, UserProfile } from '../api/types';
import {
  actionUsed, appendMessage, chatHydrated, chatReset, documentAdded, nodeProgress, runEnded, runStarted, runStateChanged, uploadFailed,
  uploadFinished, uploadStarted, type Message,
} from '../features/copilot/chatSlice';
import { streamMessage, type SseEvent } from '../features/copilot/sseClient';
import { applyPatch, hydrateFromServer, resetSession, stageFailed, stagesCleared, syncStatusChanged } from '../features/rca/rcaSlice';
import { bootFailed, signedIn, signedOut, threadChanged } from '../features/session/sessionSlice';
import { announced, composerPrefilled, conflictRaised, editingChanged, sectionErrorSet, uiReset } from '../features/ui/uiSlice';
import type { AppDispatch, RootState } from './store';

type Thunk<R = void> = (dispatch: AppDispatch, getState: () => RootState) => Promise<R> | R;

const POLL_MS = 2000;
let abort: AbortController | null = null;

function systemMessage(content: string, actions: ChatAction[] = []): Message {
  return { id: crypto.randomUUID(), role: 'assistant', content, citations: [], warnings: [], actions, attachments: [] };
}

// ---------------------------------------------------------------- session
function hydrateSession(view: SessionView, dispatch: AppDispatch): void {
  dispatch(hydrateFromServer(view.form));
  dispatch(
    chatHydrated({
      messages: (view.messages ?? []).map((m) => ({
        ...m,
        role: m.role as Message['role'],
        citations: (m.citations ?? []) as any,
        actions: (m.actions ?? []) as any,
        warnings: m.warnings ?? [],
        attachments: m.attachments ?? [],
      })),
      documents: view.documents ?? [],
    }),
  );
  dispatch(threadChanged(view.thread_id));
  setStoredThread(view.thread_id);
}

export const boot = (): Thunk => async (dispatch) => {
  if (!getToken()) {
    dispatch(signedOut());
    return;
  }
  try {
    dispatch(signedIn(await api<UserProfile>('/auth/me')));
    await dispatch(openSession());
  } catch (e) {
    if (e instanceof ApiError && e.status === 401) {
      setToken(null);
      dispatch(signedOut());
    } else {
      dispatch(bootFailed('The server could not be reached. Check that the backend is running, then reload.'));
    }
  }
};

const openSession = (): Thunk => async (dispatch) => {
  const stored = getStoredThread();
  if (stored) {
    try {
      const view = await api<SessionView>(`/sessions/${stored}`);
      hydrateSession(view, dispatch);
      if (view.active_run_id) dispatch(waitForActiveRun(view.active_run_id));
      return;
    } catch (e) {
      if (!(e instanceof ApiError) || (e.status !== 404 && e.status !== 403 && e.status !== 422)) throw e;
    }
  }
  hydrateSession(await api<SessionView>('/sessions', { method: 'POST' }), dispatch);
};

/** After a refresh mid-run the stream is gone, so follow the run by polling until the lock clears. */
const waitForActiveRun = (runId: string): Thunk => async (dispatch, getState) => {
  dispatch(runStarted(runId));
  const threadId = getState().session.threadId!;
  for (;;) {
    await new Promise((r) => setTimeout(r, POLL_MS));
    let view: SessionView;
    try {
      view = await api<SessionView>(`/sessions/${threadId}`);
    } catch (e) {
      if (!(e instanceof ApiError)) continue; // the server is restarting: keep following
      dispatch(runEnded());
      return;
    }
    dispatch(hydrateFromServer(view.form));
    if (!view.active_run_id) {
      hydrateSession(view, dispatch);
      dispatch(runEnded());
      return;
    }
  }
};

export const login = (email: string, password: string): Thunk => async (dispatch) => {
  const out = await api<{ token: string; user: UserProfile }>('/auth/login', { method: 'POST', json: { email, password } });
  setToken(out.token);
  dispatch(signedIn(out.user));
  await dispatch(openSession());
};

export const logout = (): Thunk => (dispatch) => {
  setToken(null);
  setStoredThread(null);
  dispatch(resetSession());
  dispatch(chatReset());
  dispatch(uiReset());
  dispatch(signedOut());
};

export const newInvestigation = (): Thunk => async (dispatch, getState) => {
  const { session, rca } = getState();
  // A committed record is never deleted: only its working view is left behind.
  if (session.threadId && rca.form?.record.status !== 'COMMITTED') {
    await api(`/sessions/${session.threadId}`, { method: 'DELETE' });
  }
  dispatch(resetSession());
  dispatch(chatReset());
  dispatch(uiReset());
  hydrateSession(await api<SessionView>('/sessions', { method: 'POST' }), dispatch);
};

export const resync = (): Thunk => async (dispatch, getState) => {
  const threadId = getState().session.threadId;
  if (!threadId) return;
  dispatch(hydrateFromServer(await api<RCAFormState>(`/sessions/${threadId}/form`)));
};

// ---------------------------------------------------------------- patches
/** Apply a patch only if it follows our version; otherwise fetch the full state. */
export const receivePatch = (patch: PatchEvent): Thunk => async (dispatch, getState) => {
  if (patch.from_version === getState().rca.version) dispatch(applyPatch(patch));
  else await dispatch(resync());
};

export const submitOps = (ops: PatchOp[]): Thunk<boolean> => async (dispatch, getState) => {
  const { session, rca } = getState();
  if (!ops.length) {
    dispatch(editingChanged(null));
    return true;
  }
  dispatch(syncStatusChanged('saving'));
  try {
    const patch = await api<PatchEvent>(`/sessions/${session.threadId}/form`, { method: 'PATCH', json: { base_version: rca.version, ops } });
    await dispatch(receivePatch(patch));
    dispatch(editingChanged(null));
    return true;
  } catch (e) {
    dispatch(syncStatusChanged('saved'));
    if (e instanceof ApiError && ['VERSION_CONFLICT', 'OLD_VALUE_MISMATCH'].includes(e.code)) {
      await dispatch(resync());
      dispatch(conflictRaised({ ops, message: 'The record changed while you were editing.' }));
    } else if (e instanceof ApiError) {
      dispatch(sectionErrorSet(e.message));
    } else {
      dispatch(syncStatusChanged('offline'));
      dispatch(sectionErrorSet('Connection lost. Your edit was not saved.'));
    }
    return false;
  }
};

/** Conflict resolution: re-base the user's values on what the server now holds. */
export const keepMine = (): Thunk => async (dispatch, getState) => {
  const conflict = getState().ui.conflict;
  dispatch(conflictRaised(null));
  if (!conflict) return;
  const form = getState().rca.form;
  const { getAt } = await import('../features/rca/patch');
  await dispatch(submitOps(conflict.ops.map((op) => (op.op === 'set' ? { ...op, old_value: getAt(form, op.path!) ?? null } : op))));
};

export const useNew = (): Thunk => (dispatch) => {
  dispatch(conflictRaised(null));
  dispatch(editingChanged(null));
};

export const review = (path: string, decision: 'CONFIRM' | 'REJECT' | 'RESOLVE' | 'DEFER', note?: string): Thunk<boolean> => async (dispatch, getState) => {
  const threadId = getState().session.threadId;
  try {
    const patch = await api<PatchEvent>(`/sessions/${threadId}/review`, { method: 'POST', json: { path, decision, note } });
    await dispatch(receivePatch(patch));
    return true;
  } catch (e) {
    dispatch(sectionErrorSet(e instanceof Error ? e.message : 'Could not save this review.'));
    return false;
  }
};

export const undo = (toVersion?: number): Thunk => async (dispatch, getState) => {
  const threadId = getState().session.threadId;
  try {
    const patch = await api<PatchEvent>(`/sessions/${threadId}/undo`, { method: 'POST', json: { to_version: toVersion ?? null } });
    await dispatch(receivePatch(patch));
    dispatch(appendMessage(systemMessage(patch.summary ?? 'Undone.')));
  } catch (e) {
    dispatch(appendMessage(systemMessage(e instanceof Error ? `Couldn't undo: ${e.message}` : "Couldn't undo.")));
  }
};

export const commitRecord = (password: string, meaning: string, idempotencyKey: string): Thunk<CommitResponse> => async (dispatch, getState) => {
  const { session, rca } = getState();
  const out = await api<CommitResponse>(`/sessions/${session.threadId}/commit`, {
    method: 'POST',
    headers: { 'Idempotency-Key': idempotencyKey },
    json: { base_version: rca.version, signature: { password, meaning } },
  });
  await dispatch(resync());
  dispatch(announced(`Committed as ${out.ledger_id}`));
  return out;
};

// ---------------------------------------------------------------- copilot
type SendArgs = { message?: string; attachmentIds?: string[]; ingestMode?: 'REPLACE' | 'ADD_EVIDENCE'; retryStages?: string[]; silent?: boolean };

export const sendMessage = (args: SendArgs): Thunk => async (dispatch, getState) => {
  const { session, rca, chat } = getState();
  if (!session.threadId || chat.runState === 'running' || chat.runState === 'cancelling') return;
  const message = args.message ?? '';
  const attachments = args.attachmentIds ?? [];
  if (!args.silent && (message.trim() || attachments.length)) {
    dispatch(appendMessage({ id: crypto.randomUUID(), role: 'user', content: message, citations: [], warnings: [], actions: [], attachments }));
  }
  dispatch(runStarted(null));
  dispatch(stagesCleared());
  abort = new AbortController();

  const handle = async (e: SseEvent) => {
    switch (e.event) {
      case 'run.started':
        dispatch(runStarted(e.data.run_id));
        break;
      case 'node.started':
        dispatch(nodeProgress({ node: e.data.node, label: e.data.label, status: 'running' }));
        break;
      case 'node.completed':
        dispatch(nodeProgress({ node: e.data.node, label: e.data.label, status: e.data.failed ? 'failed' : 'done' }));
        break;
      case 'patch':
        await dispatch(receivePatch(e.data as PatchEvent));
        break;
      case 'message.final':
        dispatch(
          appendMessage({
            id: e.data.message_id, role: 'assistant', content: e.data.text, citations: e.data.citations ?? [], warnings: e.data.warnings ?? [],
            actions: e.data.actions ?? [], attachments: [], patch_to_version: e.data.patch_to_version,
          }),
        );
        break;
      case 'error':
        if (e.data.node) dispatch(stageFailed(e.data.node));
        else dispatch(appendMessage(systemMessage(e.data.message, [{ type: 'retry', label: 'Retry', stages: [] }])));
        break;
      case 'run.completed':
        dispatch(runEnded());
        break;
    }
  };

  try {
    // Events are handled strictly in order so a patch is never applied out of version sequence.
    let chain: Promise<void> = Promise.resolve();
    await streamMessage(
      session.threadId,
      { message, attachment_ids: attachments, base_version: rca.version, ingest_mode: args.ingestMode ?? null, retry_stages: args.retryStages ?? [] },
      (e) => {
        chain = chain.then(() => handle(e));
      },
      abort.signal,
    );
    await chain;
    dispatch(runEnded());
  } catch (e) {
    if (e instanceof ApiError) {
      dispatch(runEnded());
      if (e.code === 'VERSION_CONFLICT') {
        await dispatch(resync());
        dispatch(appendMessage(systemMessage('Record updated elsewhere; reloaded. Please send that again.')));
      } else {
        dispatch(appendMessage(systemMessage(e.message)));
      }
      return;
    }
    if ((e as Error).name === 'AbortError') return;
    dispatch(runEnded());
    const version = getState().rca.version;
    dispatch(syncStatusChanged('offline'));
    dispatch(appendMessage(systemMessage(`Connection lost — your record is unchanged up to version ${version}. Retry?`, [{ type: 'retry', label: 'Reload record', stages: [] }])));
    try {
      await dispatch(resync());
      dispatch(syncStatusChanged('saved'));
    } catch {
      // Still offline: the form keeps showing the last good version.
    }
  }
};

export const cancelRun = (): Thunk => async (dispatch, getState) => {
  const { session, chat } = getState();
  if (!chat.runId) return;
  dispatch(runStateChanged('cancelling'));
  await api(`/sessions/${session.threadId}/runs/${chat.runId}/cancel`, { method: 'POST' });
};

export const uploadFile = (file: File, message = ''): Thunk => async (dispatch, getState) => {
  const threadId = getState().session.threadId;
  const key = crypto.randomUUID();
  dispatch(uploadStarted({ key, name: file.name, size: file.size, status: 'Validating' }));
  dispatch(runStateChanged('uploading'));
  const form = new FormData();
  form.append('file', file);
  try {
    const { document } = await api<{ document: DocumentCard }>(`/sessions/${threadId}/documents`, { method: 'POST', body: form });
    dispatch(documentAdded(document));
    dispatch(uploadFinished(key));
    dispatch(runStateChanged('idle'));
    // The card comes first, then analysis runs through the stream.
    await dispatch(sendMessage({ message, attachmentIds: [document.id] }));
  } catch (e) {
    dispatch(uploadFailed({ key, error: e instanceof Error ? e.message : 'Upload failed.' }));
    dispatch(runStateChanged('idle'));
    dispatch(appendMessage(systemMessage(`${file.name} was not accepted. Supported files are PDF, EML and TXT, up to 25 MB and 100 pages.`)));
  }
};

export const useSample = (kind: 'memo' | 'pdf' | 'email'): Thunk => async (dispatch) => {
  const response = await fetch(`${API_BASE}/samples/${kind}`, { headers: authHeaders() });
  if (!response.ok) {
    dispatch(appendMessage(systemMessage('That sample is not available on this server.')));
    return;
  }
  const names = { memo: 'Incident_Memo.txt', pdf: 'OOS_Report.pdf', email: 'Shift_Handover.eml' } as const;
  await dispatch(uploadFile(new File([await response.blob()], names[kind])));
};

export const runChatAction = (messageId: string, action: ChatAction, index: number): Thunk => async (dispatch, getState) => {
  dispatch(actionUsed(`${messageId}:${index}`));
  switch (action.type) {
    case 'undo':
      await dispatch(undo(action.to_version));
      break;
    case 'regenerate':
      await dispatch(sendMessage({ retryStages: action.stages, silent: true }));
      break;
    case 'retry':
      if (action.stages?.length) await dispatch(sendMessage({ retryStages: action.stages, silent: true }));
      else await dispatch(resync());
      break;
    case 'ingest_mode': {
      const messages = getState().chat.messages;
      const at = messages.findIndex((m) => m.id === messageId);
      const source = [...messages.slice(0, at)].reverse().find((m) => m.role === 'user');
      await dispatch(sendMessage({ message: source?.content, attachmentIds: source?.attachments, ingestMode: action.mode, silent: true }));
      break;
    }
    case 'resolve_gap':
      await dispatch(review(action.path!, 'RESOLVE', action.note));
      break;
  }
};

export { composerPrefilled };
