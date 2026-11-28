import { createSlice, type PayloadAction } from '@reduxjs/toolkit';
import type { UserProfile } from '../../api/types';

type SessionState = {
  user: UserProfile | null;
  threadId: string | null;
  status: 'booting' | 'signedOut' | 'ready' | 'error';
  error: string | null;
};

const initialState: SessionState = { user: null, threadId: null, status: 'booting', error: null };

const sessionSlice = createSlice({
  name: 'session',
  initialState,
  reducers: {
    signedIn(state, action: PayloadAction<UserProfile>) {
      state.user = action.payload;
    },
    signedOut() {
      return { ...initialState, status: 'signedOut' as const };
    },
    threadChanged(state, action: PayloadAction<string>) {
      state.threadId = action.payload;
      state.status = 'ready';
      state.error = null;
    },
    bootFailed(state, action: PayloadAction<string>) {
      state.status = 'error';
      state.error = action.payload;
    },
  },
});

export const { signedIn, signedOut, threadChanged, bootFailed } = sessionSlice.actions;
export default sessionSlice.reducer;
