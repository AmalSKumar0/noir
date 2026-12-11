export interface ThrottleInfo {
  isThrottled: boolean;
  secondsRemaining: number;
}

type ThrottleListener = (info: ThrottleInfo) => void;
const listeners = new Set<ThrottleListener>();

let currentThrottle: ThrottleInfo = {
  isThrottled: false,
  secondsRemaining: 0
};

export function subscribeToThrottle(listener: ThrottleListener) {
  listeners.add(listener);
  listener(currentThrottle);
  return () => {
    listeners.delete(listener);
  };
}

function notifyThrottle(info: ThrottleInfo) {
  currentThrottle = info;
  listeners.forEach(l => l(info));
}


/**
 * Centralized function to obtain the backend API base URL from Vite environment (.env).
 * Strips any trailing slashes or accidental '/api' suffix so consumers always receive
 * a clean base URL (e.g. "https://api.amalskumar.dev" or "http://127.0.0.1:8000").
 */
export function getApiBaseUrl(): string {
  const envUrl = import.meta.env?.VITE_API_BASE_URL;
  const fallback = import.meta.env?.DEV ? 'http://127.0.0.1:8000' : 'https://api.amalskumar.dev';
  let base = (envUrl && typeof envUrl === 'string' && envUrl.trim())
    ? envUrl.trim()
    : fallback;

  // Strip trailing slashes
  base = base.replace(/\/+$/, '');
  // If user provided a base ending with '/api', strip it so paths can append '/api/...' consistently
  if (base.endsWith('/api')) {
    base = base.replace(/\/api$/, '');
  }
  return base;
}

/**
 * Derives the WebSocket base URL corresponding to the backend API.
 * Automatically handles protocol conversion:
 *   https://api.domain.com -> wss://api.domain.com
 *   http://127.0.0.1:8000  -> ws://127.0.0.1:8000
 */
export function getWsBaseUrl(): string {
  const apiBase = getApiBaseUrl();
  const host = apiBase.replace(/^https?:\/\//, '');
  const wsProtocol = apiBase.startsWith('https') ? 'wss:' : 'ws:';
  return `${wsProtocol}//${host}`;
}

/**
 * Safely constructs a full media or asset URL (e.g. company logo, report asset).
 */
export function getMediaUrl(path?: string | null): string {
  if (!path) return '';
  if (path.startsWith('data:') || path.startsWith('http://') || path.startsWith('https://')) {
    return path;
  }
  const base = getApiBaseUrl();
  const cleanPath = path.startsWith('/') ? path : `/${path}`;
  return `${base}${cleanPath}`;
}

/** Attach credentials only for the configured backend and propagate transport errors. */
export async function apiFetch(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  const host = getApiBaseUrl();
  const source = input instanceof Request ? input : undefined;
  let path = source?.url ?? String(input);
  path = path.replace(/^https?:\/\/(localhost|127\.0\.0\.1):8000(?=\/|$)/, host);
  if (!/^https?:\/\//i.test(path)) {
    const relative = path.replace(/^\/+/, '');
    path = host + (relative.startsWith('api/') ? '/' : '/api/') + relative;
  }
  const url = new URL(path);
  url.pathname = url.pathname.replace(/\/api\/api\//g, '/api/');
  const headers = new Headers(init?.headers ?? source?.headers);
  if (!headers.has('Content-Type') && typeof init?.body === 'string') {
    try {
      JSON.parse(init.body);
      headers.set('Content-Type', 'application/json');
    } catch { /* Preserve the browser default for ordinary text. */ }
  }
  if (url.origin === new URL(host).origin && !headers.has('Authorization')) {
    const token = localStorage.getItem('access_token');
    if (token) headers.set('Authorization', `Bearer ${token}`);
  }
  const request = source ? new Request(url, source) : url;
  const response = await fetch(request, { ...init, headers });
  if (response.status === 429 && !currentThrottle.isThrottled) {
    const data = await response.clone().json().catch(() => ({}));
    const match = String(data?.detail ?? '').match(/in\s+(\d+)\s+seconds/i);
    let remaining = match ? Number(match[1]) : 60;
    notifyThrottle({ isThrottled: true, secondsRemaining: remaining });
    const timer = setInterval(() => {
      remaining -= 1;
      if (remaining <= 0) clearInterval(timer);
      notifyThrottle({ isThrottled: remaining > 0, secondsRemaining: Math.max(remaining, 0) });
    }, 1000);
  }
  return response;
}
