import { configureStore } from '@reduxjs/toolkit';
import chatReducer from '../features/copilot/chatSlice';
import rcaReducer from '../features/rca/rcaSlice';
import sessionReducer from '../features/session/sessionSlice';
import uiReducer from '../features/ui/uiSlice';
import { listenerMiddleware } from './listenerMiddleware';

export const makeStore = () =>
  configureStore({
    reducer: { session: sessionReducer, rca: rcaReducer, chat: chatReducer, ui: uiReducer },
    middleware: (getDefault) => getDefault().prepend(listenerMiddleware.middleware),
  });

export const store = makeStore();
export type AppStore = ReturnType<typeof makeStore>;
export type RootState = ReturnType<AppStore['getState']>;
export type AppDispatch = AppStore['dispatch'];
