import { useEffect, useState } from 'react';
import { CheckCircle2, KeyRound, Loader2, ShoppingCart } from 'lucide-react';
import { apiFetch } from '../api';

const CARD = 'rounded-2xl bg-slate-900/80 border border-slate-800 p-5 sm:p-6';
const PRICE = 999;

export default function DoctorArea({ lang }) {
  const isDe = lang === 'de';
  const [code, setCode] = useState('');
  const [status, setStatus] = useState(''); // '' | 'busy' | 'ok' | 'invalid' | 'limit' | 'failed'
  const [active, setActive] = useState(0);
  const [showBuyNote, setShowBuyNote] = useState(false);

  useEffect(() => {
    apiFetch('/api/doctor/license').then((r) => (r.ok ? r.json() : null)).then((d) => setActive(d?.active || 0), () => {});
  }, []);

  const submit = async (event) => {
    event.preventDefault();
    setStatus('busy');
    try {
      const res = await apiFetch('/api/doctor/license', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ code }),
      });
      if (res.status === 429) setStatus('limit');
      else if (!res.ok) setStatus('failed');
      else setStatus((await res.json()).ok ? 'ok' : 'invalid');
    } catch {
      setStatus('failed');
    }
  };

  const errors = isDe
    ? { invalid: 'Dieser Lizenzcode ist ungültig.', limit: 'Zu viele Versuche. Bitte in einigen Minuten erneut versuchen.', failed: 'Der Code konnte nicht geprüft werden. Bitte erneut versuchen.' }
    : { invalid: 'Bu lisans kodu geçersiz.', limit: 'Çok fazla deneme yaptın. Birkaç dakika sonra tekrar dene.', failed: 'Kod kontrol edilemedi. Tekrar dene.' };

  return (
    <div className="space-y-5 pb-16">
      <div>
        <h1 className="text-2xl font-bold text-white">{isDe ? 'Für Ärzte' : 'Doktorlar için'}</h1>
        <p className="mt-1 text-sm text-slate-400">
          {isDe ? 'Dieser Bereich ist nur mit einem Lizenzcode zugänglich.' : 'Bu bölüme yalnızca lisans koduyla girilir.'}
        </p>
      </div>

      {status === 'ok' ? (
        <section role="status" className={`${CARD} flex gap-3`}>
          <CheckCircle2 className="w-6 h-6 shrink-0 text-emerald-400" />
          <div>
            <h2 className="text-base font-bold text-white">{isDe ? 'Deine Lizenz ist gültig' : 'Lisansın geçerli'}</h2>
            <p className="mt-1 text-sm text-slate-400">
              {isDe ? 'Die Inhalte für Ärzte sind noch in Vorbereitung.' : 'Doktorlara özel içerik henüz hazırlanıyor.'}
            </p>
          </div>
        </section>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <form onSubmit={submit} className={CARD}>
            <h2 className="flex items-center gap-2 text-base font-bold text-white">
              <KeyRound className="w-4 h-4 text-teal-400" />
              <span>{isDe ? 'Lizenzcode eingeben' : 'Lisans kodunu gir'}</span>
            </h2>
            <input value={code} onChange={(e) => { setCode(e.target.value); setStatus(''); }} dir="ltr" maxLength={64}
              autoComplete="off" spellCheck={false} aria-label={isDe ? 'Lizenzcode' : 'Lisans kodu'} placeholder={isDe ? 'Lizenzcode' : 'Lisans kodu'}
              className="mt-4 w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-teal-500" />
            {errors[status] && <p role="alert" className="mt-2 text-xs text-rose-300">{errors[status]}</p>}
            <button type="submit" disabled={!code.trim() || status === 'busy'}
              className="mt-4 inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white text-xs font-bold">
              {status === 'busy' && <Loader2 className="w-4 h-4 animate-spin" />}
              <span>{isDe ? 'Weiter' : 'Giriş yap'}</span>
            </button>
          </form>

          <section className={CARD}>
            <h2 className="text-base font-bold text-white">{isDe ? 'Lizenz kaufen' : 'Lisans satın al'}</h2>
            <p className="mt-3 flex text-3xl font-bold text-white"><bdi dir="ltr">{PRICE} €</bdi></p>
            {active > 0 && (
              <p className="mt-1 text-xs text-slate-400">
                <span>{isDe ? 'Aktive Lizenzen:' : 'Aktif lisanslar:'}</span> <b className="text-slate-200">{active}</b>
              </p>
            )}
            <button type="button" onClick={() => setShowBuyNote(true)}
              className="mt-4 inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-teal-500/50 bg-teal-500/10 hover:bg-teal-500/20 text-teal-200 text-xs font-bold">
              <ShoppingCart className="w-4 h-4" />
              <span>{isDe ? 'Lizenz kaufen' : 'Lisans satın al'}</span>
            </button>
            {showBuyNote && (
              <p role="status" className="mt-3 text-xs text-amber-200">
                {isDe ? 'Der Verkauf ist noch nicht gestartet. Die Inhalte für Ärzte sind in Vorbereitung.' : 'Satış henüz başlamadı. Doktorlara özel içerik hazırlanıyor.'}
              </p>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
