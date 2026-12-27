// Testler, sonuçlar ve sınav denemeleri bu tarayıcıda yedeklenir: ücretsiz sunucu uykuya geçince
// verisi silinir, yeni misafir oturumu açılırken buradan geri yüklenir. Yalnızca misafirler için.
const DB_NAME = 'altug_ai_records';
const STORE = 'backup';

function run(mode, action) {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open(DB_NAME, 1);
    open.onupgradeneeded = () => open.result.createObjectStore(STORE);
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
      const db = open.result;
      const tx = db.transaction(STORE, mode);
      const request = action(tx.objectStore(STORE));
      tx.oncomplete = () => { db.close(); resolve(request.result); };
      tx.onerror = tx.onabort = () => { db.close(); reject(tx.error); };
    };
  });
}

const request = (token, options = {}) =>
  fetch('/api/records', { ...options, headers: { Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(15000) });

/** Yedek başka (silinmiş) bir oturuma aitse bu oturuma yükler. Yedek güncellenebilir durumdaysa true döner. */
export async function restoreRecords(user, token) {
  if (user?.role !== 'guest') return false;
  try {
    const saved = await run('readonly', (store) => store.get('records'));
    if (!saved || saved.userId === user.id) return true;
    const res = await request(token, { method: 'POST', body: saved.data });
    // Bozuk yedek hiç yüklenemez; geçici hatada ise yedek korunur ve sonra yeniden denenir.
    if (!res.ok && res.status !== 400) return false;
    await run('readwrite', (store) => store.put({ ...saved, userId: user.id }, 'records'));
    return true;
  } catch {
    return false;
  }
}

let timer = null;

/** Bir kayıt değişince çağrılır; art arda gelen çağrılar tek yedekte birleşir. */
export function backupRecords(user, token) {
  if (user?.role !== 'guest') return;
  clearTimeout(timer);
  timer = setTimeout(async () => {
    if (!(await restoreRecords(user, token))) return;
    try {
      const res = await request(token);
      if (!res.ok) return;
      const data = await res.text();
      await run('readwrite', (store) => store.put({ userId: user.id, data }, 'records'));
    } catch { /* Yedek bir sonraki kayıtta yeniden denenir. */ }
  }, 800);
}
