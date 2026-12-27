import { useEffect, useState } from 'react';

// Yarım kalan sınav, sayfa yenilenince veya telefon sekmeyi kapatınca kaybolmasın.
// Sekme kapatılınca tarayıcı bu veriyi kendisi siler.
const PREFIX = 'sinav_taslak:';

const read = (key, initial) => {
  try {
    const raw = sessionStorage.getItem(PREFIX + key);
    return raw === null ? initial : JSON.parse(raw);
  } catch {
    return initial;
  }
};

export function useDraft(key, initial) {
  const [value, setValue] = useState(() => read(key, initial));
  useEffect(() => {
    try {
      sessionStorage.setItem(PREFIX + key, JSON.stringify(value));
    } catch { /* Yer yoksa taslak yalnızca açık sayfada kalır. */ }
  }, [key, value]);
  return [value, setValue];
}

export function clearDrafts(keyStart = '') {
  try {
    Object.keys(sessionStorage).filter((k) => k.startsWith(PREFIX + keyStart)).forEach((k) => sessionStorage.removeItem(k));
  } catch { /* Depolama kapalıysa silinecek taslak da yoktur. */ }
}
