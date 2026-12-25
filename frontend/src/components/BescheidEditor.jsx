import { useState } from 'react';
import { FileUp, ShieldAlert } from 'lucide-react';
import { apiFetch } from '../api';

const toFields = (plan) =>
  Object.fromEntries([...(plan?.areas || []), ...(plan?.practical || [])].map((i) => [i.id, String(i.hours)]));

export default function BescheidEditor({ isDe, allKbs, domains, plan, onSave, onClose, aiPayload, ensureKey }) {
  const [fields, setFields] = useState(() => toFields(plan));
  const [reading, setReading] = useState(false);
  const [message, setMessage] = useState(null); // { ok, text }

  const readFile = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file || !ensureKey()) return;
    setReading(true);
    setMessage(null);
    try {
      const form = new FormData();
      form.append('file', file);
      Object.entries(aiPayload).forEach(([key, value]) => value && form.append(key, value));
      const res = await apiFetch('/api/kp/bescheid', { method: 'POST', body: form });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : '');
      setFields(toFields(data.plan));
      setMessage({
        ok: true,
        text: isDe
          ? 'Gelesen. Vergleiche die Stunden mit deinem Bescheid und speichere dann.'
          : 'Okundu. Saatleri Bescheid’ınla karşılaştır, doğruysa kaydet.',
      });
    } catch (err) {
      setMessage({
        ok: false,
        text: (err instanceof TypeError ? '' : err.message)
          || (isDe ? 'Datei konnte nicht gelesen werden. Du kannst die Stunden auch selbst eintragen.' : 'Dosya okunamadı. Saatleri elle de girebilirsin.'),
      });
    } finally {
      setReading(false);
    }
  };

  const collect = (items) =>
    items.map(({ id }) => ({ id, hours: Number.parseInt(fields[id], 10) || 0 })).filter((i) => i.hours > 0);
  const next = { areas: collect(allKbs), practical: collect(domains) };
  const isEmpty = !next.areas.length && !next.practical.length;

  const row = (item, code) => (
    <label key={item.id} className="flex items-center gap-3 py-2">
      {code && <span className="w-9 shrink-0 text-xs font-bold text-teal-300">{code}</span>}
      <span className="flex-1 min-w-0 text-xs text-slate-300 leading-snug">{isDe ? item.title_de : item.title_tr}</span>
      <input
        type="number" inputMode="numeric" min="0" max="3000" placeholder="0"
        value={fields[item.id] || ''}
        onChange={(e) => setFields((prev) => ({ ...prev, [item.id]: e.target.value }))}
        className="w-20 shrink-0 bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-sm text-end text-slate-100 focus:outline-none focus:border-teal-500"
      />
      <span className="w-7 shrink-0 text-[11px] text-slate-500">{isDe ? 'Std.' : 'saat'}</span>
    </label>
  );

  return (
    <div className="border-t border-slate-800 pt-5 space-y-5">
      <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 flex gap-3">
        <ShieldAlert className="w-5 h-5 shrink-0 text-amber-300" />
        <div className="text-xs leading-relaxed text-amber-100/90 space-y-1.5">
          <p className="font-bold text-amber-200">
            {isDe ? 'Bitte keine Seite mit persönlichen Daten hochladen' : 'Kişisel bilgilerinin olduğu sayfayı yüklemeni tavsiye etmiyoruz'}
          </p>
          <p>
            {isDe
              ? 'Für eine passende Prüfung brauchen wir nur die Stunden aus deinem Defizitbescheid. Die Seite mit der Stundentabelle genügt.'
              : 'Sana uygun sınav hazırlayabilmemiz için yalnızca açık bildirimindeki (Defizitbescheid) saatlere ihtiyacımız var. Saat tablosunun olduğu sayfa yeterli.'}
          </p>
          <p>
            {isDe
              ? 'Fotos und gescannte PDFs gehen unverändert an deinen KI-Anbieter. Decke Name, Adresse und Aktenzeichen vorher ab. Die Datei wird auf dieser Website nicht gespeichert.'
              : 'Fotoğraflar ve taranmış PDF’ler olduğu gibi yapay zeka sağlayıcına gider; adını, adresini ve dosya numaranı önceden kapat. Dosya bu sitede saklanmaz.'}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <label className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-teal-600 text-white text-xs font-bold focus-within:ring-2 focus-within:ring-teal-300 ${reading ? 'opacity-60' : 'hover:bg-teal-500 cursor-pointer'}`}>
          <FileUp className="w-4 h-4" />
          <span>{reading ? (isDe ? 'Wird gelesen...' : 'Okunuyor...') : (isDe ? 'PDF oder Foto wählen' : 'PDF veya fotoğraf seç')}</span>
          <input type="file" accept="application/pdf,image/jpeg,image/png" className="sr-only" disabled={reading} onChange={readFile} />
        </label>
        <span className="text-xs text-slate-400">
          {isDe ? 'oder Stunden selbst eintragen, ganz ohne Datei und API-Schlüssel' : 'ya da saatleri elle gir; dosya ve API anahtarı gerekmez'}
        </span>
      </div>

      {message && (
        <p role="status" className={`text-xs font-semibold ${message.ok ? 'text-emerald-300' : 'text-rose-300'}`}>{message.text}</p>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-x-8 gap-y-4">
        <div>
          <h3 className="text-xs font-bold text-slate-200 mb-1">{isDe ? 'Theorie: Kompetenzbereiche' : 'Teorik: yetkinlik alanları'}</h3>
          <div className="divide-y divide-slate-800">{allKbs.map((kb) => row(kb, kb.id))}</div>
        </div>
        <div>
          <h3 className="text-xs font-bold text-slate-200 mb-1">{isDe ? 'Praxis: Einsatzbereiche' : 'Pratik: çalışma alanları'}</h3>
          <div className="divide-y divide-slate-800">{domains.map((d) => row(d))}</div>
          <p className="mt-3 text-[11px] text-slate-500">
            {isDe ? 'Bereiche, die nicht in deinem Bescheid stehen, leer lassen.' : 'Bescheid’ında olmayan alanları boş bırak.'}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        <button type="button" disabled={isEmpty} onClick={() => { onSave(next); onClose(); }}
          className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-500 disabled:opacity-40 text-white text-xs font-bold">
          {isDe ? 'Plan speichern' : 'Planı kaydet'}
        </button>
        <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold">
          {isDe ? 'Abbrechen' : 'Vazgeç'}
        </button>
        {plan && (
          <button type="button" onClick={() => { onSave(null); onClose(); }} className="px-4 py-2 rounded-xl text-slate-400 hover:text-rose-300 text-xs font-semibold">
            {isDe ? 'Meinen Plan löschen' : 'Planımı sil'}
          </button>
        )}
      </div>
    </div>
  );
}
