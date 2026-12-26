import { useState } from 'react';
import { apiFetch } from './api';

export const PROVIDERS = {
  gemini: {
    name: 'Google Gemini',
    keyHint: 'API key',
    keyUrl: 'https://aistudio.google.com/app/apikey',
    models: [
      { id: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash Lite (Yüksek Kota)' },
      { id: 'gemini-3.8-flash', label: 'Gemini 3.8 Flash' },
      { id: 'gemini-3.6-flash', label: 'Gemini 3.6 Flash' },
      { id: 'gemini-helium', label: 'Gemini Helium' },
    ],
  },
  nvidia: {
    name: 'NVIDIA NIM',
    keyHint: 'nvapi-...',
    keyUrl: 'https://build.nvidia.com',
    models: [
      { id: 'meta/llama-3.3-70b-instruct', label: 'Meta Llama 3.3 70B Instruct' },
      { id: 'meta/llama-3.1-70b-instruct', label: 'Meta Llama 3.1 70B Instruct' },
      { id: 'meta/llama-3.1-8b-instruct', label: 'Meta Llama 3.1 8B Instruct (Hızlı)' },
      { id: 'nvidia/llama-3.1-nemotron-70b-instruct', label: 'NVIDIA Nemotron 70B Instruct' },
      { id: 'qwen/qwen2.5-72b-instruct', label: 'Qwen 2.5 72B Instruct' },
    ],
  },
  groq: {
    name: 'Groq',
    keyHint: 'gsk_...',
    keyUrl: 'https://console.groq.com/keys',
    models: [
      { id: 'llama-3.3-70b-versatile', label: 'Llama 3.3 70B Versatile' },
      { id: 'llama-3.1-8b-instant', label: 'Llama 3.1 8B Instant (Ultra Hızlı)' },
      { id: 'meta-llama/llama-4-scout-17b-16e-instruct', label: 'Llama 4 Scout 17B' },
      { id: 'qwen/qwen3-32b', label: 'Qwen 3 32B' },
    ],
  },
  openrouter: {
    name: 'OpenRouter',
    keyHint: 'sk-or-...',
    keyUrl: 'https://openrouter.ai/keys',
    models: [
      { id: 'meta-llama/llama-3.3-70b-instruct:free', label: 'Llama 3.3 70B (Free)' },
      { id: 'google/gemini-2.5-flash', label: 'Gemini 2.5 Flash (OpenRouter)' },
    ],
  },
  openai: {
    name: 'OpenAI',
    keyHint: 'sk-...',
    keyUrl: 'https://platform.openai.com/api-keys',
    models: [
      { id: 'gpt-4o-mini', label: 'GPT-4o Mini' },
      { id: 'gpt-4.1-mini', label: 'GPT-4.1 Mini' },
    ],
  },
};

// Cihazda hatırlanan anahtarlar yalnızca kullanıcı kutuyu işaretlerse yazılır.
// Misafir kimliği sunucu sıfırlanınca değiştiği için misafirler ortak alan kullanır;
// üye hesapları birbirinin anahtarını görmez.
const storageKey = (user) =>
  `altug_v2_keys:${!user || user.role === 'guest' ? 'guest' : user.id}`;

export function readDeviceKeys(user) {
  try {
    const saved = JSON.parse(localStorage.getItem(storageKey(user)) || '{}');
    return saved && typeof saved === 'object' ? saved : {};
  } catch {
    return {};
  }
}

function writeDeviceKeys(user, keys) {
  if (Object.keys(keys).length) localStorage.setItem(storageKey(user), JSON.stringify(keys));
  else localStorage.removeItem(storageKey(user));
}

const postJson = (url, body) =>
  apiFetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });

const saveKeyOnServer = async (provider, key) => {
  const res = await postJson('/api/settings', { provider, provider_api_key: key });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
};

// Sunucu verisi silindiyse cihazda hatırlanan anahtarları geri yükler. Geri yüklenen varsa true döner.
export async function restoreDeviceKeys(user, providerKeys) {
  const missing = Object.entries(readDeviceKeys(user)).filter(([p]) => PROVIDERS[p] && !providerKeys?.[p]);
  const results = await Promise.allSettled(missing.map(([p, key]) => saveKeyOnServer(p, key)));
  return results.some((r) => r.status === 'fulfilled');
}

const readPreference = (name) => {
  try {
    return localStorage.getItem(name) || '';
  } catch {
    return '';
  }
};

const writePreference = (name, value) => {
  try {
    localStorage.setItem(name, value);
  } catch {
    // Tercih saklanamazsa seçim bu oturumda geçerli kalır.
  }
};

// Sınavlar dışındaki bölümler (soru üretme, sohbet) için seçili sağlayıcı; onun anahtarı yoksa anahtarı olan ilk sağlayıcı.
export function sharedAiPayload(user, providerKeys) {
  const device = readDeviceKeys(user);
  const chosen = readPreference('altug_v2_provider');
  const provider = [chosen, ...Object.keys(PROVIDERS)].find((p) => PROVIDERS[p] && (providerKeys?.[p] || device[p])) || 'gemini';
  const model = readPreference('altug_v2_model');
  // Gemini modeli genel ayarlardan gelir; onu sunucu ekler.
  const useModel = provider !== 'gemini' && PROVIDERS[provider].models.some((m) => m.id === model);
  return { provider, ...(useModel ? { model_name: model } : {}), ...(device[provider] ? { api_key: device[provider] } : {}) };
}

export function useAiSettings({ user, providerKeys, onSettingsChanged }) {
  const [provider, setProvider] = useState(() => {
    const saved = readPreference('altug_v2_provider');
    return PROVIDERS[saved] ? saved : 'gemini';
  });
  const [model, setModel] = useState(() => {
    const saved = readPreference('altug_v2_model');
    const { models } = PROVIDERS[provider];
    return models.some((m) => m.id === saved) ? saved : models[0].id;
  });
  const [typedKey, setTypedKey] = useState('');
  const [deviceKeys, setDeviceKeys] = useState(() => readDeviceKeys(user));

  const deviceKey = deviceKeys[provider] || '';
  const activeKey = typedKey.trim() || deviceKey;

  const selectModel = (next) => {
    setModel(next);
    writePreference('altug_v2_model', next);
  };

  const selectProvider = (next) => {
    setProvider(next);
    setTypedKey('');
    writePreference('altug_v2_provider', next);
    selectModel(PROVIDERS[next].models[0].id);
  };

  const setDeviceKey = (key) => {
    const next = { ...deviceKeys };
    if (key) next[provider] = key;
    else delete next[provider];
    writeDeviceKeys(user, next);
    setDeviceKeys(next);
  };

  const saveKey = async (remember) => {
    const key = activeKey;
    await saveKeyOnServer(provider, key);
    await onSettingsChanged?.();
    setDeviceKey(remember ? key : '');
    setTypedKey('');
  };

  const deleteKey = async () => {
    setDeviceKey('');
    setTypedKey('');
    const res = await apiFetch(`/api/settings/provider-key/${provider}`, { method: 'DELETE' });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    await onSettingsChanged?.();
  };

  const testKey = async () => {
    const res = await postJson('/api/settings/test-key', {
      provider,
      model_name: model,
      ...(activeKey ? { api_key: activeKey } : {}),
    });
    if (res.status === 429) return 'rate_limit';
    if (!res.ok) return 'network';
    return (await res.json()).code;
  };

  return {
    provider, model, typedKey, deviceKey, setTypedKey, selectProvider, selectModel,
    setDeviceKey, saveKey, deleteKey, testKey,
    // İlk kurulum rehberi yazarken değil, anahtar kaydedilince kaybolur.
    needsSetup: Boolean(providerKeys) && !providerKeys[provider] && !deviceKey,
    isSaved: Boolean(providerKeys?.[provider]) || Boolean(deviceKey),
    // Ayarlar henüz yüklenmediyse eksik sayma.
    isMissing: Boolean(providerKeys) && !providerKeys[provider] && !activeKey,
    payload: { provider, model_name: model, ...(activeKey ? { api_key: activeKey } : {}) },
  };
}
