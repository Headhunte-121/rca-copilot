import { createSlice, type PayloadAction } from '@reduxjs/toolkit';
import type { PatchOp } from '../../api/types';

export type Conflict = { ops: PatchOp[]; message: string };

type UiState = {
  editingSection: string | null;
  methodologyView: 'FIVE_WHYS' | 'FISHBONE';
  openPopover: string | null;
  announcement: string;
  composerDraft: string | null;
  conflict: Conflict | null;
  auditOpen: boolean;
  aiSettingsOpen: boolean;
  mobilePane: 'form' | 'copilot';
  sectionError: string | null;
};

const initialState: UiState = {
  editingSection: null,
  methodologyView: 'FIVE_WHYS',
  openPopover: null,
  announcement: '',
  composerDraft: null,
  conflict: null,
  auditOpen: false,
  aiSettingsOpen: false,
  mobilePane: 'form',
  sectionError: null,
};

const uiSlice = createSlice({
  name: 'ui',
  initialState,
  reducers: {
    editingChanged(state, action: PayloadAction<string | null>) {
      state.editingSection = action.payload;
      state.sectionError = null;
    },
    methodologyViewChanged(state, action: PayloadAction<UiState['methodologyView']>) {
      state.methodologyView = action.payload;
    },
    announced(state, action: PayloadAction<string>) {
      state.announcement = action.payload;
    },
    composerPrefilled(state, action: PayloadAction<string | null>) {
      state.composerDraft = action.payload;
      if (action.payload) state.mobilePane = 'copilot';
    },
    conflictRaised(state, action: PayloadAction<Conflict | null>) {
      state.conflict = action.payload;
    },
    auditToggled(state, action: PayloadAction<boolean>) {
      state.auditOpen = action.payload;
    },
    aiSettingsToggled(state, action: PayloadAction<boolean>) {
      state.aiSettingsOpen = action.payload;
    },
    mobilePaneChanged(state, action: PayloadAction<UiState['mobilePane']>) {
      state.mobilePane = action.payload;
    },
    sectionErrorSet(state, action: PayloadAction<string | null>) {
      state.sectionError = action.payload;
    },
    uiReset() {
      return initialState;
    },
  },
});

export const {
  editingChanged, methodologyViewChanged, announced, composerPrefilled, conflictRaised, auditToggled, aiSettingsToggled, mobilePaneChanged, sectionErrorSet, uiReset,
} = uiSlice.actions;
export default uiSlice.reducer;
