import { Check, X } from 'lucide-react';

const KEY = 'sinav_kilavuz_kapali';

export function isGuideClosed() {
  try {
    return localStorage.getItem(KEY) === '1';
  } catch {
    return false;
  }
}

export function rememberGuideClosed() {
  try {
    localStorage.setItem(KEY, '1');
  } catch { /* Saklanamazsa kılavuz bir sonraki açılışta yeniden görünür. */ }
}

/** İlk kullanım kılavuzu. done: her adımın tamamlanıp tamamlanmadığı. */
export default function StartGuide({ isDe, done, onKey, onBescheid, onBooks, onStart, onClose }) {
  const steps = [
    {
      done: done.key,
      required: true,
      title: isDe ? 'API-Schlüssel hinzufügen' : 'API anahtarını ekle',
      text: isDe
        ? 'Damit erstellt und bewertet die KI deine Prüfungen. Bei Gemini gibt es ein kostenloses Kontingent. Wir zeigen dir, wie du den Schlüssel bekommst.'
        : 'Yapay zeka sınavlarını bununla hazırlar ve puanlar. Gemini’de ücretsiz kota var. Anahtarı nasıl alacağını adım adım gösteriyoruz.',
      action: isDe ? 'Schlüssel hinzufügen' : 'Anahtar ekle',
      onClick: onKey,
    },
    {
      done: done.bescheid,
      optional: true,
      title: isDe ? 'Stunden aus dem Bescheid eintragen' : 'Bescheid’ındaki saatleri gir',
      text: isDe
        ? 'Dann kommen die mündlichen Fragen aus deinen Defizitbereichen. Seiten mit persönlichen Daten bitte nicht hochladen.'
        : 'Sözlü sorular senin eksik alanlarından gelir. Kişisel bilgilerinin olduğu sayfayı yükleme.',
      action: isDe ? 'Bescheid hinzufügen' : 'Bescheid ekle',
      onClick: onBescheid,
    },
    {
      done: done.books,
      optional: true,
      title: isDe ? 'Eigene Bücher hochladen' : 'Kitaplarını yükle',
      text: isDe
        ? 'Lade deine PDFs hoch, um Fragen aus deinen eigenen Büchern zu bekommen. Ohne Bücher geht es auch.'
        : 'Soruların kendi kitaplarından gelmesini istersen PDF’lerini yükle. Kitap yüklemeden de çalışabilirsin.',
      action: isDe ? 'Zur PDF-Bibliothek' : 'PDF kütüphanesine git',
      onClick: onBooks,
    },
    {
      done: done.exam,
      title: isDe ? 'Erste Prüfung starten' : 'İlk sınavını başlat',
      text: isDe
        ? 'Fall erstellen, Antworten schreiben, bewerten lassen. Du bekommst eine Note und Musterlösungen.'
        : 'Vaka üret, cevaplarını yaz, değerlendir. Not ve örnek cevaplar alırsın.',
      action: isDe ? 'Zur mündlichen Prüfung' : 'Sözlü sınava git',
      onClick: onStart,
    },
  ];
  const current = steps.findIndex((s) => !s.done && !s.optional);

  const sections = isDe
    ? [
        ['Mündliche Prüfung', 'Fallbeispiel vorbereiten, dann Fragen der Kommission beantworten.'],
        ['Praktische Prüfung', 'Vier Phasen am Patienten, von der Vorbereitung bis zur Übergabe.'],
        ['12-Fragen-Fall', 'Zweisprachiger Fall mit 12 Fragen, auch als PDF zum Ausdrucken.'],
        ['FSP Sprachprüfung', 'Regeln der 16 Bundesländer, Gesprächstraining und Redemittel.'],
        ['Anamnese lösen', 'Foto oder Text einer Anamnese hochladen und erklären lassen.'],
      ]
    : [
        ['Sözlü Sınav', 'Vakaya hazırlan, sonra komisyonun sorularını yanıtla.'],
        ['Pratik Sınav', 'Hazırlıktan teslime kadar hasta başında 4 aşama.'],
        ['12 Soruluk Vaka', 'İki dilli, 12 soruluk vaka. PDF olarak yazdırabilirsin.'],
        ['FSP Dil Sınavı', '16 eyaletin kuralları, konuşma pratiği ve hazır kalıplar.'],
        ['Anamnez Çöz', 'Anamnez fotoğrafı veya metni yükle, adım adım açıklasın.'],
      ];

  return (
    <section aria-labelledby="start-guide-title" className="no-print rounded-2xl border border-teal-500/40 bg-slate-900 p-5 space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
        <div>
          <h2 id="start-guide-title" className="text-lg font-bold text-white">
            {isDe ? 'Zum ersten Mal hier? In 4 Schritten startklar' : 'İlk kez mi geldin? 4 adımda başla'}
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            {isDe ? 'Die Sprache kannst du oben jederzeit ändern.' : 'Dili istediğin zaman üstteki menüden değiştirebilirsin.'}
          </p>
        </div>
        <button type="button" onClick={onClose}
          className="self-start shrink-0 inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl border border-slate-600 hover:border-slate-400 text-slate-200 text-xs font-bold">
          <X className="w-3.5 h-3.5" />
          <span>{current === -1 ? (isDe ? 'Anleitung schließen' : 'Kılavuzu kapat') : (isDe ? 'Anleitung überspringen' : 'Kılavuzu atla')}</span>
        </button>
      </div>

      <ol className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-5">
        {steps.map((step, index) => (
          <li key={step.title} className="flex gap-3">
            <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-xs font-bold ${
              step.done ? 'bg-emerald-500/20 text-emerald-300' : index === current ? 'bg-teal-600 text-white' : 'bg-slate-800 text-slate-300'
            }`}>
              {step.done ? <Check className="w-4 h-4" role="img" aria-label={isDe ? 'Erledigt' : 'Tamamlandı'} /> : index + 1}
            </span>
            <div className="min-w-0 flex flex-col items-start flex-1">
              <h3 className="text-sm font-bold text-slate-100 leading-snug">{step.title}</h3>
              {step.required && <span className="mt-0.5 text-[11px] font-bold text-amber-300">{isDe ? 'Erforderlich' : 'Zorunlu'}</span>}
              {step.optional && <span className="mt-0.5 text-[11px] text-slate-500">{isDe ? 'Freiwillig' : 'İsteğe bağlı'}</span>}
              <p className="mt-1 mb-3 text-xs leading-relaxed text-slate-400">{step.text}</p>
              {!step.done && (
                <button type="button" onClick={step.onClick}
                  className={`mt-auto px-3.5 py-2 rounded-lg text-xs font-bold ${
                    index === current ? 'bg-teal-600 hover:bg-teal-500 text-white' : 'bg-slate-800 hover:bg-slate-700 text-slate-200'
                  }`}>
                  {step.action}
                </button>
              )}
            </div>
          </li>
        ))}
      </ol>

      <details className="border-t border-slate-800 pt-4">
        <summary className="cursor-pointer text-xs font-bold text-teal-300">{isDe ? 'Was finde ich in welchem Bereich?' : 'Hangi bölüm ne işe yarar?'}</summary>
        <dl className="mt-3 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-x-6 gap-y-3">
          {sections.map(([name, text]) => (
            <div key={name}>
              <dt className="text-xs font-bold text-slate-200">{name}</dt>
              <dd className="mt-0.5 text-xs text-slate-400 leading-relaxed">{text}</dd>
            </div>
          ))}
        </dl>
      </details>
    </section>
  );
}
