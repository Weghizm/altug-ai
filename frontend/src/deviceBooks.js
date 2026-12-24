import { apiFetch, getAuthToken } from './api';

// Kitapların çıkarılmış metni bu tarayıcıda saklanır; sunucu verisi silinirse buradan geri yüklenir.
// Yalnızca misafir oturumlarında kullanılır: üye hesaplarının kitapları ortak tarayıcıda kalmaz.
const DB_NAME = 'altug_ai_books';
const STORE = 'books';

export const usesDeviceBooks = (user) => user?.role === 'guest' && 'indexedDB' in window;

let dbPromise = null;

function openDb() {
  if (!dbPromise) {
    dbPromise = new Promise((resolve, reject) => {
      const request = indexedDB.open(DB_NAME, 1);
      request.onupgradeneeded = () => request.result.createObjectStore(STORE, { keyPath: 'id' });
      request.onsuccess = () => {
        request.result.onclose = () => { dbPromise = null; };
        resolve(request.result);
      };
      request.onerror = () => reject(request.error);
    }).catch((err) => {
      dbPromise = null;
      throw err;
    });
  }
  return dbPromise;
}

async function run(mode, action) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, mode);
    const request = action(tx.objectStore(STORE));
    tx.oncomplete = () => resolve(request.result);
    tx.onerror = tx.onabort = () => reject(tx.error || new Error('Kitap cihaza kaydedilemedi.'));
  });
}

export const listDeviceBookIds = () => run('readonly', (store) => store.getAllKeys());
export const deleteDeviceBook = (id) => run('readwrite', (store) => store.delete(id));

export async function saveDeviceBook(id) {
  const res = await apiFetch(`/api/documents/${id}/backup`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = await res.arrayBuffer();
  await run('readwrite', (store) => store.put({ id, data }));
  // Tarayıcı yer açmak için bu veriyi kendiliğinden silmesin.
  navigator.storage?.persist?.().catch(() => {});
}

async function restoreBook(id, data) {
  const res = await apiFetch(`/api/documents/restore?doc_id=${encodeURIComponent(id)}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/octet-stream' },
    body: data,
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const { document } = await res.json();
  if (document.id !== id) {
    await run('readwrite', (store) => {
      store.delete(id);
      return store.put({ id: document.id, data });
    });
  }
  return document;
}

// Aynı anda açık iki sekme aynı kitapları iki kez göndermesin.
const exclusive = (task) => (navigator.locks ? navigator.locks.request('altug-books', task) : task());

/**
 * Sunucuda eksik kitapları geri yükler, cihazda eksik olanları da indirip saklar.
 * onProgress(sıra, toplam) ve onRestored(belge, eskiKimlik) her kitapta çağrılır. Geri yüklenemeyen sayısını döner.
 */
export function syncDeviceBooks(serverIds, { onProgress, onRestored }) {
  return exclusive(async () => {
    const token = getAuthToken();
    const onServer = new Set(serverIds);
    const local = await listDeviceBookIds();
    const missing = local.filter((id) => !onServer.has(id));
    let failed = 0;
    for (const [index, id] of missing.entries()) {
      if (token !== getAuthToken()) return failed;
      const record = await run('readonly', (store) => store.get(id));
      if (!record) continue;
      onProgress(index + 1, missing.length);
      try {
        onRestored(await restoreBook(id, record.data), id);
      } catch {
        failed += 1;
      }
    }
    for (const id of serverIds.filter((serverId) => !local.includes(serverId))) {
      if (token !== getAuthToken()) return failed;
      await saveDeviceBook(id).catch(() => {});
    }
    return failed;
  });
}
