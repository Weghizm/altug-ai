import React from 'react';
import { ExternalLink } from 'lucide-react';
import { PROVIDERS } from '../aiSettings';

// İlk anahtarını alacaklar için adımlar. Anahtar kaydedilince panel bunu göstermez.
export default function KeyGuide({ provider, isDe, onUseGemini }) {
  const { name, keyUrl } = PROVIDERS[provider];
  const isGemini = provider === 'gemini';
  const site = isGemini ? 'Google AI Studio' : name;

  const steps = isDe
    ? [
        [`${site} öffnen`, isGemini ? 'Mit Ihrem Google-Konto anmelden und die Nutzungsbedingungen akzeptieren.' : 'Anmelden oder ein Konto erstellen.'],
        ['Schlüssel erstellen', isGemini ? '„Create API key“ (API-Schlüssel erstellen) anklicken. Falls nach einem Projekt gefragt wird, das vorgeschlagene nehmen.' : 'Im Bereich „API Keys“ einen neuen Schlüssel erstellen.'],
        ['Schlüssel kopieren', 'Das Kopiersymbol neben dem langen Code anklicken.'],
        ['Hier einfügen', 'Unten ins Feld „API-Schlüssel“ einfügen und „Schlüssel speichern“ drücken.'],
      ]
    : [
        [`${site} sayfasını aç`, isGemini ? 'Google hesabınla giriş yap, çıkan şartları kabul et.' : 'Giriş yap veya hesap oluştur.'],
        ['Anahtar oluştur', isGemini ? '“Create API key” (API anahtarı oluştur) düğmesine bas. Proje sorarsa önerileni seç.' : '“API Keys” bölümünden yeni bir anahtar oluştur.'],
        ['Anahtarı kopyala', 'Uzun kodun yanındaki kopyala simgesine bas.'],
        ['Buraya yapıştır', 'Aşağıdaki “API anahtarı” kutusuna yapıştır ve “Anahtarı kaydet”e bas.'],
      ];

  return (
    <section aria-label={isDe ? 'Anleitung zum API-Schlüssel' : 'API anahtarı rehberi'} className="rounded-xl bg-slate-950 border border-slate-800 p-4">
      <h3 className="text-sm font-bold text-slate-100">
        {isDe ? 'Zum ersten Mal hier? So bekommen Sie Ihren Schlüssel' : 'İlk kez mi alıyorsun? 4 adımda anahtarını al'}
      </h3>
      <p className="mt-1 text-xs leading-relaxed text-slate-400">
        {isDe
          ? 'Ein API-Schlüssel ist ein langer Code, mit dem diese Seite die KI in Ihrem Namen nutzt.'
          : 'API anahtarı, bu sitenin yapay zekayı senin adına kullanmasını sağlayan uzun bir koddur.'}
        {isGemini && (isDe ? ' Bei Gemini gibt es ein kostenloses Kontingent, ohne Kreditkarte.' : ' Gemini’de ücretsiz kota var, kredi kartı gerekmez.')}
      </p>

      <ol className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {steps.map(([title, text], index) => (
          <li key={title} className="flex gap-3">
            <span aria-hidden="true" className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-teal-600 text-xs font-bold text-white">{index + 1}</span>
            <div className="min-w-0 text-xs leading-relaxed">
              <p className="pt-0.5 font-bold text-slate-100">{title}</p>
              <p className="mt-1 text-slate-400">{text}</p>
              {index === 0 && (
                <a href={keyUrl} target="_blank" rel="noreferrer"
                  className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3 py-2 font-bold text-white hover:bg-teal-500">
                  {isDe ? 'Seite öffnen' : 'Sayfayı aç'} <ExternalLink className="w-3 h-3" />
                </a>
              )}
            </div>
          </li>
        ))}
      </ol>

      <p className="mt-4 text-[11px] leading-relaxed text-slate-400">
        {isDe
          ? 'Behandeln Sie den Schlüssel wie ein Passwort und geben Sie ihn nicht weiter. Keine echten Patientendaten eingeben.'
          : 'Anahtar şifre gibidir, kimseyle paylaşma. Yapay zekaya gerçek hasta bilgisi yazma.'}
        {!isGemini && (
          <button type="button" onClick={onUseGemini} className="ms-1 font-semibold text-teal-300 hover:underline">
            {isDe ? 'Einfacher für den Anfang: Google Gemini' : 'İlk kez alıyorsan Google Gemini daha kolay, ona geç'}
          </button>
        )}
      </p>
    </section>
  );
}
