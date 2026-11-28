import type { components } from './generated';

type S = components['schemas'];
export type RCAFormState = S['RCAFormState'];
export type FieldMeta = S['FieldMeta'];
export type Evidence = S['Evidence'];
export type DocumentCard = S['DocumentCard'];
export type UserProfile = S['UserProfile'];
export type ChatMessageOut = S['ChatMessageOut'];
export type SessionView = S['SessionView'];
export type CommitResponse = S['CommitResponse'];
export type FiveWhy = S['FiveWhy'];
export type CapaItem = S['CapaItem'];
export type EvidenceGapItem = S['EvidenceGapItem'];
export type FishboneCategory = S['FishboneCategory'];
export type AiSettings = S['AiSettings'];

export type PatchOp = {
  op: 'set' | 'add' | 'remove' | 'mark_stale' | 'clear_stale' | 'review';
  path?: string;
  paths?: string[];
  value?: unknown;
  old_value?: unknown;
  index?: number | null;
  status?: string;
};

export type PatchEvent = {
  from_version: number;
  to_version: number;
  source: string;
  run_id?: string | null;
  ops: PatchOp[];
  summary?: string | null;
  meta_changes: Record<string, FieldMeta | null>;
  stale: string[];
  record: Partial<RCAFormState['record']>;
  stale_added?: string[];
};

export type ChatAction = {
  type: 'undo' | 'regenerate' | 'retry' | 'ingest_mode' | 'resolve_gap';
  label: string;
  to_version?: number;
  stages?: string[];
  mode?: 'REPLACE' | 'ADD_EVIDENCE';
  path?: string;
  note?: string;
};

export type GateFailure = { gate: string; message: string; path: string };
