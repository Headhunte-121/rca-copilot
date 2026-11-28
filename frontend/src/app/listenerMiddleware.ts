import { createListenerMiddleware } from '@reduxjs/toolkit';
import { applyPatch, pulseAdded, pulseCleared } from '../features/rca/rcaSlice';
import { changedPaths } from '../features/rca/patch';
import { announced } from '../features/ui/uiSlice';

export const PULSE_MS = 1500;

export const listenerMiddleware = createListenerMiddleware();

// Differential pulse: derive changed paths from ops, glow for 1.5 s, announce politely.
listenerMiddleware.startListening({
  actionCreator: applyPatch,
  effect: (action, api) => {
    const paths = changedPaths(action.payload.ops);
    for (const path of paths) {
      api.dispatch(pulseAdded(path));
      setTimeout(() => api.dispatch(pulseCleared(path)), PULSE_MS);
    }
    if (action.payload.summary) api.dispatch(announced(action.payload.summary));
  },
});
