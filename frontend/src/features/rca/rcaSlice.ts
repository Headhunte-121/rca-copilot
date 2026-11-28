import { createSlice, type PayloadAction } from '@reduxjs/toolkit';
import type { PatchEvent, RCAFormState } from '../../api/types';
import { applyPatchToForm } from './patch';

export type SyncStatus = 'saved' | 'saving' | 'offline';

export type RcaState = {
  form: RCAFormState | null;
  version: number;
  pulses: string[];
  syncStatus: SyncStatus;
  runState: { failedStages: string[] };
};

const initialState: RcaState = { form: null, version: 0, pulses: [], syncStatus: 'saved', runState: { failedStages: [] } };

const rcaSlice = createSlice({
  name: 'rca',
  initialState,
  reducers: {
    hydrateFromServer(state, action: PayloadAction<RCAFormState>) {
      state.form = action.payload;
      state.version = action.payload.record.version ?? 0;
      state.syncStatus = 'saved';
    },
    applyPatch(state, action: PayloadAction<PatchEvent>) {
      if (!state.form) return;
      applyPatchToForm(state.form, action.payload);
      state.version = action.payload.to_version;
      state.syncStatus = 'saved';
    },
    resetSession() {
      return initialState;
    },
    pulseAdded(state, action: PayloadAction<string>) {
      if (!state.pulses.includes(action.payload)) state.pulses.push(action.payload);
    },
    pulseCleared(state, action: PayloadAction<string>) {
      state.pulses = state.pulses.filter((p) => p !== action.payload);
    },
    syncStatusChanged(state, action: PayloadAction<SyncStatus>) {
      state.syncStatus = action.payload;
    },
    stageFailed(state, action: PayloadAction<string>) {
      if (!state.runState.failedStages.includes(action.payload)) state.runState.failedStages.push(action.payload);
    },
    stagesCleared(state) {
      state.runState.failedStages = [];
    },
  },
});

export const { hydrateFromServer, applyPatch, resetSession, pulseAdded, pulseCleared, syncStatusChanged, stageFailed, stagesCleared } =
  rcaSlice.actions;
export default rcaSlice.reducer;
