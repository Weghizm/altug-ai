import { tx } from './i18nRuntime';
import { backupRecords, restoreRecords } from './deviceRecords';

/** Sunucunun hata açıklaması; metin değilse (ör. doğrulama listesi) verilen metin. */
export const errorDetail = (data, fallback) => (typeof data?.detail === 'string' && data.detail ? data.detail : fallback);

const TOKEN_KEY = 'altug_ai_auth_token';
const USER_KEY = 'altug_ai_auth_user';

export function getAuthToken() {
  return localStorage.getItem(TOKEN_KEY) || '';
}

export function setAuthToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export function getAuthUser() {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setAuthUser(user) {
  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  } else {
    localStorage.removeItem(USER_KEY);
  }
}

export const saveRecordsOnDevice = () => backupRecords(getAuthUser(), getAuthToken());

export function clearAuthSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

let guestRequest = null;

// Giriş ekranı olmadan oturum açar. Aynı anda gelen istekler tek misafir oturumunu paylaşır.
// Üyelik sunucuda açıksa (ALTUG_MEMBERSHIP=on) null döner.
export function startGuestSession() {
  if (!guestRequest) {
    guestRequest = (async () => {
      const res = await fetch('/api/auth/guest', { method: 'POST' });
      if (res.status === 403) return null;
      if (!res.ok) throw new Error('Oturum başlatılamadı.');
      const data = await res.json();
      setAuthToken(data.token);
      setAuthUser(data.user);
      await restoreRecords(data.user, data.token);
      return data.user;
    })().finally(() => { guestRequest = null; });
  }
  return guestRequest;
}

export async function apiFetch(url, options = {}, retried = false) {
  const token = getAuthToken();
  const headers = new Headers(options.headers || {});
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const res = await fetch(url, {
    ...options,
    headers,
  });

  if (res.status === 401 && !url.startsWith('/api/auth/login') && !url.startsWith('/api/auth/register')) {
    // Sunucu verisi sıfırlanınca eski oturum geçersiz kalır: yeni misafir oturumu açıp isteği tekrarla.
    if (token === getAuthToken()) {
      clearAuthSession();
      const user = await startGuestSession().catch(() => null);
      window.dispatchEvent(new CustomEvent(user ? 'auth:renewed' : 'auth:unauthorized', { detail: user }));
    } else if (guestRequest) {
      await guestRequest.catch(() => null);
    }
    if (!retried && getAuthToken()) return apiFetch(url, options, true);
  }

  return res;
}

export const downloadAuthorizedPdf = (url, filename) =>
  downloadPdf(url, filename).catch(() => window.alert(tx('PDF indirilemedi. Tekrar deneyin.')));

async function downloadPdf(url, fallbackFilename = 'quiz.pdf') {
  const res = await apiFetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const blob = await res.blob();
  const blobUrl = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = blobUrl;
  a.download = fallbackFilename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(blobUrl), 5000);
}
