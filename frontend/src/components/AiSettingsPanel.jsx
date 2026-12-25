import React, { useState } from 'react';
import { CheckCircle2, ExternalLink, Loader2, Trash2, X, XCircle } from 'lucide-react';
import { PROVIDERS } from '../aiSettings';
import KeyGuide from './KeyGuide';
import { tx } from '../i18nRuntime';

const RESULTS = {
  tr: {
    ok: 'Anahtar çalışıyor, seçili model yanıt verdi.',
    missing: 'Önce bir API anahtarı girin.',
    invalid_key: 'Anahtar geçersiz veya yetkisiz.',
    quota: 'Anahtar kabul edildi ama kullanım kotası dolu. Biraz bekleyin veya başka model seçin.',
    model: 'Seçili model bu anahtarla kullanılamıyor. Başka bir model seçin.',
    rate_limit: 'Çok sık test ettiniz. Birkaç dakika sonra deneyin.',
    network: 'Sağlayıcıya ulaşılamadı. Biraz sonra tekrar deneyin.',
    saved: 'Anahtar kaydedildi.',
    deleted: 'Anahtar silindi.',
    failed: 'İşlem tamamlanamadı. Tekrar deneyin.',
  },
  de: {
    ok: 'Schlüssel funktioniert, das gewählte Modell antwortet.',
    missing: 'Bitte zuerst einen API-Schlüssel eingeben.',
    invalid_key: 'Schlüssel ist ungültig oder nicht berechtigt.',
    quota: 'Schlüssel akzeptiert, aber das Kontingent ist erschöpft. Bitte warten oder ein anderes Modell wählen.',
    model: 'Das gewählte Modell ist mit diesem Schlüssel nicht verfügbar.',
    rate_limit: 'Zu viele Tests. Bitte in einigen Minuten erneut versuchen.',
    network: 'Anbieter nicht erreichbar. Bitte später erneut versuchen.',
    saved: 'Schlüssel gespeichert.',
    deleted: 'Schlüssel gelöscht.',
    failed: 'Vorgang fehlgeschlagen. Bitte erneut versuchen.',
  },
};

const FIELD = 'w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2.5 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-teal-500';

export default function AiSettingsPanel({ ai, lang, onClose, onSave }) {
  const isDe = lang === 'de';
  const provider = PROVIDERS[ai.provider];
  const [remember, setRemember] = useState(Boolean(ai.deviceKey));
  const [busy, setBusy] = useState('');
  const [result, setResult] = useState('');

  const run = async (name, action) => {
    setBusy(name);
    setResult('');
    try {
      setResult(await action());
    } catch {
      setResult('failed');
    } finally {
      setBusy('');
    }
  };

  const handleProvider = (next) => {
    ai.selectProvider(next);
    setRemember(false);
    setResult('');
  };

  const handleRemember = (checked) => {
    setRemember(checked);
    if (!checked && ai.deviceKey) ai.setDeviceKey('');
  };

  const handleSave = (e) => {
    e.preventDefault();
    onSave?.();
    run('save', async () => {
      await ai.saveKey(remember);
      return 'saved';
    });
  };

  const handleDelete = () => {
    if (!window.confirm(tx(isDe ? 'Gespeicherten Schlüssel löschen?' : 'Kayıtlı anahtar silinsin mi?'))) return;
    run('delete', async () => {
      await ai.deleteKey();
      setRemember(false);
      return 'deleted';
    });
  };

  const isGood = ['ok', 'saved', 'deleted'].includes(result);
  const canTest = !ai.isMissing && !busy;

  return (
    <form onSubmit={handleSave} className="no-print rounded-2xl bg-slate-900 border border-slate-700 p-4 sm:p-5 space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-sm font-bold text-slate-100">{isDe ? 'KI-Einstellungen' : 'Yapay zeka ayarları'}</h2>
          <p className="text-xs text-slate-400 mt-0.5">
            {isDe ? 'Gilt für alle Bereiche in diesem Menü.' : 'Bu menüdeki bütün bölümlerde geçerlidir.'}
          </p>
        </div>
        <button type="button" onClick={onClose} aria-label={isDe ? 'Schließen' : 'Kapat'}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800">
          <X className="w-4 h-4" />
        </button>
      </div>

      {ai.needsSetup && <KeyGuide provider={ai.provider} isDe={isDe} onUseGemini={() => handleProvider('gemini')} />}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        <label className="block space-y-1.5">
          <span className="block text-xs font-semibold text-slate-300">{isDe ? 'Anbieter' : 'Sağlayıcı'}</span>
          <select value={ai.provider} onChange={(e) => handleProvider(e.target.value)} className={FIELD}>
            {Object.entries(PROVIDERS).map(([id, p]) => <option key={id} value={id}>{p.name}</option>)}
          </select>
        </label>

        <label className="block space-y-1.5">
          <span className="block text-xs font-semibold text-slate-300">{isDe ? 'Modell' : 'Model'}</span>
          <select value={ai.model} onChange={(e) => { ai.selectModel(e.target.value); setResult(''); }} className={FIELD}>
            {provider.models.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
          </select>
        </label>

        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <label htmlFor="ai-api-key" className="text-xs font-semibold text-slate-300">
              {isDe ? 'API-Schlüssel' : 'API anahtarı'}
            </label>
            <a href={provider.keyUrl} target="_blank" rel="noreferrer"
              className="inline-flex items-center gap-1 text-[11px] leading-4 text-teal-400 hover:text-teal-300">
              {isDe ? 'Schlüssel holen' : 'Anahtar al'} <ExternalLink className="w-3 h-3" />
            </a>
          </div>
          <input
            id="ai-api-key"
            type="password"
            autoComplete="off"
            value={ai.typedKey}
            onChange={(e) => { ai.setTypedKey(e.target.value); setResult(''); }}
            placeholder={ai.isSaved
              ? (isDe ? 'Gespeichert (zum Ändern eingeben)' : 'Kayıtlı (değiştirmek için yapıştırın)')
              : provider.keyHint}
            className={FIELD}
          />
        </div>
      </div>

      <label className="flex items-start gap-2.5 text-xs text-slate-300 cursor-pointer">
        <input type="checkbox" checked={remember} onChange={(e) => handleRemember(e.target.checked)}
          className="mt-0.5 accent-teal-500" />
        <span>
          <span className="font-semibold">{isDe ? 'Auf diesem Gerät merken' : 'Bu cihazda hatırla'}</span>
          <span className="block text-slate-400 mt-0.5">
            {isDe
              ? 'Der Schlüssel bleibt auch nach einem Server-Neustart erhalten. Auf gemeinsam genutzten Geräten nicht aktivieren.'
              : 'Sunucu yeniden başlasa da anahtar silinmez. Ortak kullanılan bilgisayarda işaretlemeyin.'}
          </span>
          {remember && !ai.deviceKey && !ai.typedKey.trim() && (
            <span className="block text-amber-300 mt-1">
              {isDe ? 'Zum Merken den Schlüssel erneut eingeben und speichern.' : 'Hatırlamak için anahtarı yeniden yapıştırıp kaydedin.'}
            </span>
          )}
        </span>
      </label>

      <div className="flex flex-wrap items-center gap-2 pt-3 border-t border-slate-800">
        <button type="submit" disabled={Boolean(busy) || !ai.typedKey.trim()}
          className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-500 disabled:opacity-40 text-white text-xs font-bold">
          {busy === 'save' ? (isDe ? 'Speichert...' : 'Kaydediliyor...') : (isDe ? 'Schlüssel speichern' : 'Anahtarı kaydet')}
        </button>
        <button type="button" disabled={!canTest} onClick={() => run('test', ai.testKey)}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 disabled:opacity-40 border border-slate-700 text-slate-200 text-xs font-bold">
          {busy === 'test' && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
          {isDe ? 'Schlüssel testen' : 'Anahtarı test et'}
        </button>
        {ai.isSaved && (
          <button type="button" disabled={Boolean(busy)} onClick={handleDelete}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-slate-400 hover:text-rose-300 text-xs font-semibold">
            <Trash2 className="w-3.5 h-3.5" /> {isDe ? 'Löschen' : 'Sil'}
          </button>
        )}
        {result && (
          <span role="status" className={`inline-flex items-center gap-1.5 text-xs font-medium ${isGood ? 'text-emerald-300' : 'text-amber-300'}`}>
            {isGood ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <XCircle className="w-4 h-4 shrink-0" />}
            {RESULTS[isDe ? 'de' : 'tr'][result] || RESULTS[isDe ? 'de' : 'tr'].failed}
          </span>
        )}
      </div>
    </form>
  );
}
