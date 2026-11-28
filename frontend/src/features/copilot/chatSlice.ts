import { createSlice, type PayloadAction } from '@reduxjs/toolkit';
import type { ChatAction, DocumentCard, Evidence } from '../../api/types';

export type RunState = 'idle' | 'uploading' | 'running' | 'cancelling' | 'error';

export type Message = {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  citations: Evidence[];
  warnings: string[];
  actions: ChatAction[];
  attachments: string[];
  patch_to_version?: number | null;
};

export type NodeProgress = { node: string; label: string; status: 'running' | 'done' | 'failed' };
export type PendingUpload = { key: string; name: string; size: number; status: 'Validating' | 'Failed'; error?: string };

type ChatState = {
  messages: Message[];
  runState: RunState;
  runId: string | null;
  progress: NodeProgress[];
  documents: Record<string, DocumentCard>;
  uploads: PendingUpload[];
  usedActions: string[];
};

const initialState: ChatState = { messages: [], runState: 'idle', runId: null, progress: [], documents: {}, uploads: [], usedActions: [] };

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    chatHydrated(state, action: PayloadAction<{ messages: Message[]; documents: DocumentCard[] }>) {
      state.messages = action.payload.messages;
      state.documents = Object.fromEntries(action.payload.documents.map((d) => [d.id, d]));
    },
    appendMessage(state, action: PayloadAction<Message>) {
      state.messages.push(action.payload);
    },
    runStateChanged(state, action: PayloadAction<RunState>) {
      state.runState = action.payload;
    },
    runStarted(state, action: PayloadAction<string | null>) {
      state.runId = action.payload;
      state.runState = 'running';
      state.progress = [];
    },
    runEnded(state) {
      state.runId = null;
      state.runState = 'idle';
      state.progress = [];
    },
    nodeProgress(state, action: PayloadAction<NodeProgress>) {
      const i = state.progress.findIndex((p) => p.node === action.payload.node);
      if (i >= 0) state.progress[i] = action.payload;
      else state.progress.push(action.payload);
    },
    documentAdded(state, action: PayloadAction<DocumentCard>) {
      state.documents[action.payload.id] = action.payload;
    },
    uploadStarted(state, action: PayloadAction<PendingUpload>) {
      state.uploads.push(action.payload);
    },
    uploadFinished(state, action: PayloadAction<string>) {
      state.uploads = state.uploads.filter((u) => u.key !== action.payload);
    },
    uploadFailed(state, action: PayloadAction<{ key: string; error: string }>) {
      const u = state.uploads.find((x) => x.key === action.payload.key);
      if (u) {
        u.status = 'Failed';
        u.error = action.payload.error;
      }
    },
    actionUsed(state, action: PayloadAction<string>) {
      state.usedActions.push(action.payload);
    },
    chatReset() {
      return initialState;
    },
  },
});

export const {
  chatHydrated, appendMessage, runStateChanged, runStarted, runEnded, nodeProgress, documentAdded, uploadStarted, uploadFinished, uploadFailed,
  actionUsed, chatReset,
} = chatSlice.actions;
export default chatSlice.reducer;
