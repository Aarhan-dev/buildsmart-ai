import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';

const PROD_API_FALLBACK = 'https://buildsmart-ai-miu0.onrender.com/api';

/** Always returns a base URL ending in "/api" (VITE_API_URL may be set with or without it). */
const getBaseURL = (): string => {
  const configured = (import.meta.env.VITE_API_URL || '').trim();
  if (configured) {
    const trimmed = configured.replace(/\/+$/, '');
    return trimmed.endsWith('/api') ? trimmed : `${trimmed}/api`;
  }

  // Production: Vercel frontend → Render backend
  if (typeof window !== 'undefined' && window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1') {
    return PROD_API_FALLBACK;
  }

  // Local development fallback
  return 'http://localhost:8000/api';
};

export const API_BASE_URL = getBaseURL();
/** Backend origin (without /api), used for the lightweight /health endpoint. */
export const API_ORIGIN = API_BASE_URL.replace(/\/api$/, '');

// Render's free tier sleeps after ~15 min idle; the first request then waits while the
// instance boots (often 30–60 s). Give a single attempt enough time to survive that
// instead of failing at an arbitrary short timeout.
const TIME_ZONE = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
const REQUEST_TIMEOUT_MS = 75_000;
const SLOW_REQUEST_THRESHOLD_MS = 4_000;
const MAX_RETRIES = 2;

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: REQUEST_TIMEOUT_MS,
  headers: {
    'Content-Type': 'application/json',
  },
});

// ---------------------------------------------------------------------------
// Connection state: lets the UI show "waking up the server" instead of a dead spinner.
// ---------------------------------------------------------------------------
export type ConnectionState = 'ok' | 'slow';
type Listener = (state: ConnectionState) => void;
const listeners = new Set<Listener>();
let slowRequests = 0;
let connectionState: ConnectionState = 'ok';

const emitState = () => {
  const next: ConnectionState = slowRequests > 0 ? 'slow' : 'ok';
  if (next !== connectionState) {
    connectionState = next;
    listeners.forEach(l => l(next));
  }
};

export const subscribeConnectionState = (listener: Listener) => {
  listeners.add(listener);
  listener(connectionState);
  return () => { listeners.delete(listener); };
};

type TrackedConfig = InternalAxiosRequestConfig & {
  _slowTimer?: ReturnType<typeof setTimeout>;
  _markedSlow?: boolean;
  _retryCount?: number;
};

const startTracking = (config: TrackedConfig) => {
  if (config.timeout === 0) return; // uploads show their own progress
  config._slowTimer = setTimeout(() => {
    config._markedSlow = true;
    slowRequests += 1;
    emitState();
  }, SLOW_REQUEST_THRESHOLD_MS);
};

const stopTracking = (config?: TrackedConfig) => {
  if (!config) return;
  if (config._slowTimer) clearTimeout(config._slowTimer);
  if (config._markedSlow) {
    config._markedSlow = false;
    slowRequests = Math.max(0, slowRequests - 1);
    emitState();
  }
};

// ---------------------------------------------------------------------------
// Session expiry
// ---------------------------------------------------------------------------
export const SESSION_EXPIRED_EVENT = 'buildsmart:session-expired';
export const AUTH_NOTICE_KEY = 'buildsmart_auth_notice';
const AUTH_ENDPOINTS = ['/auth/login', '/auth/send-signup-otp', '/auth/resend-signup-otp', '/auth/verify-signup-otp', '/auth/reset-password', '/auth/forgot-password', '/auth/signup-link', '/auth/resend-link', '/auth/check-link', '/auth/confirm-link', '/auth/reset-link', '/auth/check-back', '/auth/finish-link', '/auth/logout'];

export const clearStoredSession = () => {
  localStorage.removeItem('buildsmart_token');
  localStorage.removeItem('buildsmart_current_user');
  localStorage.removeItem('buildsmart_user');
};

// ---------------------------------------------------------------------------
// Interceptors
// ---------------------------------------------------------------------------
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('buildsmart_token');

  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  // Lets the server cut days, report periods and due dates in the user's own zone.
  config.headers?.set('X-Time-Zone', TIME_ZONE);

  // If payload is FormData, delete Content-Type so browser sets multipart boundary automatically
  if (config.data instanceof FormData && config.headers) {
    delete config.headers['Content-Type'];
  }

  startTracking(config as TrackedConfig);
  return config;
});

// ---------------------------------------------------------------------------
// A browser gives the same bare "network error" for a server that is down, a lost connection and
// a page address the server refuses. Ask the health endpoint, which any page may read, to tell them apart.
// ---------------------------------------------------------------------------
type UnreachableError = AxiosError & { why?: string };

const whyUnreachable = async (error: AxiosError): Promise<string> => {
  if (!navigator.onLine) return 'You are offline. Check your internet connection and try again.';
  if (error.code === 'ECONNABORTED') return 'The server took too long to answer. It may be starting after a quiet period. Please try again in a minute.';
  try {
    const res = await fetch(`${API_ORIGIN}/health`, { cache: 'no-store', signal: AbortSignal.timeout(10_000) });
    const health = await res.json();
    if (health.origin_allowed === false) {
      return `This address (${window.location.host}) is not allowed to use the SafeSite 360 server.${health.app_url ? ` Open ${health.app_url} instead.` : ' Use the main address of the site.'}`;
    }
    if (res.ok) return 'The connection was interrupted. Please try again.';
  } catch { /* not reachable at all */ }
  return 'The server cannot be reached right now. Please try again in a minute.';
};

const isRetryable = (error: AxiosError, config: TrackedConfig): boolean => {
  const method = (config.method || 'get').toLowerCase();
  const status = error.response?.status;
  const gatewayError = status === 502 || status === 503 || status === 504;
  const noResponse = !error.response && error.code !== 'ERR_CANCELED';

  // Safe/idempotent requests: retry on gateway errors, timeouts and dropped connections.
  if (['get', 'head', 'options', 'put'].includes(method)) {
    return gatewayError || noResponse;
  }
  // POST (login, OTP...): only retry when the server/proxy reports it did not process the
  // request, so we never double-send an OTP or double-submit a verification.
  return gatewayError;
};

const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

api.interceptors.response.use(
  (response) => {
    stopTracking(response.config as TrackedConfig);
    return response;
  },
  async (error: AxiosError) => {
    const config = error.config as TrackedConfig | undefined;
    stopTracking(config);

    if (config && isRetryable(error, config) && (config._retryCount ?? 0) < MAX_RETRIES) {
      config._retryCount = (config._retryCount ?? 0) + 1;
      const retryAfter = Number(error.response?.headers?.['retry-after']);
      const delay = Number.isFinite(retryAfter) && retryAfter > 0
        ? Math.min(retryAfter * 1000, 10_000)
        : 1500 * 2 ** (config._retryCount - 1);
      await sleep(delay);
      return api.request(config);
    }

    if (error.response?.status === 401) {
      const url = config?.url || '';
      const isAuthCall = AUTH_ENDPOINTS.some(p => url.includes(p));
      const hadToken = !!localStorage.getItem('buildsmart_token');
      if (!isAuthCall && hadToken) {
        clearStoredSession();
        try {
          sessionStorage.setItem(AUTH_NOTICE_KEY, 'Your session has expired. Please sign in again.');
        } catch { /* storage unavailable */ }
        if (typeof window !== 'undefined') {
          window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
        }
      }
    }

    if (!error.response && error.code !== 'ERR_CANCELED') (error as UnreachableError).why = await whyUnreachable(error);
    return Promise.reject(error);
  }
);

// ---------------------------------------------------------------------------
// Warm-up: one cheap request so the backend starts booting while the user is still
// looking at the page / typing credentials. No polling.
// ---------------------------------------------------------------------------
let lastWarmUp = 0;
export const warmUpBackend = () => {
  const now = Date.now();
  if (now - lastWarmUp < 60_000) return;
  lastWarmUp = now;
  fetch(`${API_ORIGIN}/health`, { method: 'GET', cache: 'no-store', mode: 'cors' }).catch(() => {
    /* best effort */
  });
};

/** Human-readable message for an API error, distinguishing "server unreachable" from app errors. */
export const describeApiError = (error: any, fallback: string): string => {
  const detail = error?.response?.data?.detail;
  if (typeof detail === 'string' && detail) return detail;
  if (!error?.response) return error?.why || fallback;
  return error?.message || fallback;
};

export default api;
