export const API_BASE = '/api/v1';

const TOKEN_KEY = 'rca-copilot.token';
const THREAD_KEY = 'rca-copilot.thread';

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string | null): void {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    // Storage can be blocked; the session then simply lasts for this page load.
  }
}

let token: string | null = read(TOKEN_KEY);

export const getToken = () => token;
export const setToken = (t: string | null) => {
  token = t;
  write(TOKEN_KEY, t);
};
export const getStoredThread = () => read(THREAD_KEY);
export const setStoredThread = (id: string | null) => write(THREAD_KEY, id);

export class ApiError extends Error {
  status: number;
  code: string;
  body: Record<string, any>;

  constructor(status: number, body: Record<string, any>) {
    super(body.detail || body.title || `Request failed (${status})`);
    this.status = status;
    this.code = body.code || `HTTP_${status}`;
    this.body = body;
  }
}

export function authHeaders(): Record<string, string> {
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function api<T = any>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, ...rest } = init;
  const headers: Record<string, string> = { ...authHeaders(), ...((rest.headers as Record<string, string>) || {}) };
  if (json !== undefined) headers['Content-Type'] = 'application/json';
  const response = await fetch(`${API_BASE}${path}`, {
    ...rest,
    headers,
    body: json !== undefined ? JSON.stringify(json) : rest.body,
  });
  if (response.status === 204) return undefined as T;
  const isJson = (response.headers.get('content-type') || '').includes('json');
  const body = isJson ? await response.json() : {};
  if (!response.ok) throw new ApiError(response.status, body);
  return body as T;
}
