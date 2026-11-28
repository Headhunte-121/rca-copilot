import type { PatchEvent, PatchOp } from '../../api/types';

/** Path grammar shared with the server: section.field, section.list[id].field. */
function tokens(path: string): Array<[string, string | null]> {
  return path.split('.').map((part) => {
    const m = /^([A-Za-z0-9_]+)(?:\[([A-Za-z0-9_]+)\])?$/.exec(part);
    if (!m) throw new Error(`Bad path: ${path}`);
    return [m[1], m[2] ?? null];
  });
}

export function getAt(root: any, path: string): any {
  let cur = root;
  for (const [name, id] of tokens(path)) {
    cur = cur?.[name];
    if (id !== null) cur = Array.isArray(cur) ? cur.find((x) => x.id === id) : undefined;
    if (cur === undefined) return undefined;
  }
  return cur;
}

function setAt(root: any, path: string, value: unknown): void {
  const toks = tokens(path);
  const [lastName, lastId] = toks[toks.length - 1];
  const parentPath = toks.slice(0, -1);
  let cur = root;
  for (const [name, id] of parentPath) {
    cur = cur[name];
    if (id !== null) cur = cur.find((x: any) => x.id === id);
  }
  if (lastId === null) {
    cur[lastName] = value;
    return;
  }
  const list = cur[lastName];
  const i = list.findIndex((x: any) => x.id === lastId);
  list[i] = value;
}

function removeAt(root: any, path: string): void {
  const open = path.lastIndexOf('[');
  const id = path.slice(open + 1, -1);
  const list = getAt(root, path.slice(0, open));
  const i = list.findIndex((x: any) => x.id === id);
  if (i >= 0) list.splice(i, 1);
}

/** Apply a server patch to a draft of the form. The caller has already checked from_version. */
export function applyPatchToForm(form: any, patch: PatchEvent): void {
  for (const op of patch.ops) {
    if (op.op === 'set') setAt(form, op.path!, op.value);
    else if (op.op === 'add') {
      const list = getAt(form, op.path!);
      if (op.index === null || op.index === undefined) list.push(op.value);
      else list.splice(op.index, 0, op.value);
    } else if (op.op === 'remove') removeAt(form, op.path!);
  }
  for (const [key, meta] of Object.entries(patch.meta_changes || {})) {
    if (meta === null) delete form.meta[key];
    else form.meta[key] = meta;
  }
  form.stale = patch.stale;
  form.record = { ...form.record, ...patch.record, version: patch.to_version };
}

/** Paths whose fields should pulse: only those actually changed. */
export function changedPaths(ops: PatchOp[]): string[] {
  const out: string[] = [];
  for (const op of ops) {
    if (op.op === 'set' || op.op === 'remove' || op.op === 'review') out.push(op.path!);
    else if (op.op === 'add') out.push(`${op.path}[${(op.value as any).id}]`);
    else if (op.op === 'mark_stale' || op.op === 'clear_stale') out.push(...(op.paths ?? []));
  }
  return out;
}
