// İngilizce, Farsça ve Arapça: arayüzdeki Türkçe metinler anahtar olarak kullanılır, çeviri ekrana
// basılırken yapılır (bkz. i18n-jsx). Sözlük yalnızca dil seçilince indirilir;
// Türkçede hiçbir ek işlem yapılmaz. Almanca sözlük yalnızca kodda Almancası olmayan metinleri içerir.
const LOADERS = {
  de: () => import('./locales/de.js'),
  en: () => import('./locales/en.js'),
  fa: () => import('./locales/fa.js'),
  ar: () => import('./locales/ar.js'),
};
const DATE_LOCALES = { tr: 'tr-TR', de: 'de-DE', en: 'en-GB', fa: 'fa-IR-u-ca-gregory-nu-latn', ar: 'ar-u-ca-gregory-nu-latn' };
const STORAGE_KEY = 'sinav_dil';
const RLM = '\u200F'; // Latin harfle başlayan cümlenin de sağdan sola akmasını sağlar.

export const LANGUAGES = [
  { id: 'tr', name: 'Türkçe' },
  { id: 'de', name: 'Deutsch' },
  { id: 'en', name: 'English' },
  { id: 'fa', name: 'فارسی' },
  { id: 'ar', name: 'العربية' },
];

let current = 'tr';
let words = null;
let patterns = [];
let cache = new Map();

export const isTranslating = () => words !== null;
export const percent = (n) => (current === 'tr' ? `%${n}` : `${n} %`);
export const dateLocale = () => DATE_LOCALES[current];

export function savedLanguage() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    return LANGUAGES.some((l) => l.id === saved) ? saved : 'tr';
  } catch {
    return 'tr';
  }
}

export async function loadLanguage(lang) {
  const entries = LOADERS[lang] ? (await LOADERS[lang]()).default : null;
  current = lang;
  cache = new Map();
  words = entries && new Map(Object.entries(entries));
  patterns = Object.entries(entries || {})
    .filter(([key]) => key.includes('{}'))
    .map(([key, value]) => ({
      regex: new RegExp(`^${key.split('{}').map((s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('([\\s\\S]*?)')}$`),
      value,
    }));
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === 'fa' || lang === 'ar' ? 'rtl' : 'ltr';
  try {
    localStorage.setItem(STORAGE_KEY, lang);
  } catch { /* Gizli sekmede dil yalnızca bu oturumda geçerli olur. */ }
}

function translate(key) {
  const exact = words.get(key);
  if (exact !== undefined) return exact;
  if (key.length > 400) return null;
  for (const { regex, value } of patterns) {
    const match = regex.exec(key);
    if (match) {
      let i = 0;
      return value.replace(/\{\}/g, () => tx(match[++i]));
    }
  }
  return null;
}

/** Türkçe arayüz metnini seçili dile çevirir; bilinmeyen metni olduğu gibi döner. */
export function tx(text) {
  if (!words || typeof text !== 'string' || !text) return text;
  const hit = cache.get(text);
  if (hit !== undefined) return hit;
  const key = text.trim();
  const found = key && translate(key);
  let result = text;
  if (found) {
    const mark = /^[^\u0600-\u06FF]*[A-Za-z]/.test(found) && /[\u0600-\u06FF]/.test(found) ? RLM : '';
    const start = text.indexOf(key);
    result = text.slice(0, start) + mark + found + text.slice(start + key.length);
  }
  if (cache.size > 3000) cache.clear();
  cache.set(text, result);
  return result;
}

/** Panoya kopyalanan raporlar için satır satır çeviri. */
export const txLines = (text) => (words ? text.split('\n').map(tx).join('\n') : text);
