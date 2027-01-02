// Yeni sürüm yayınlanınca açık sayfanın henüz inmemiş parçaları sunucudan silinir.
// Sayfa bir kez yenilenir; yarım sınav taslak olarak durur (bkz. useDraft.js).
const KEY = 'sinav_yenilendi';

window.addEventListener('vite:preloadError', (event) => {
  try {
    if (Date.now() - Number(sessionStorage.getItem(KEY) || 0) < 60000) return;
    sessionStorage.setItem(KEY, Date.now());
  } catch { return; }
  event.preventDefault();
  window.location.reload();
});
