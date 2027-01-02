import { ExternalLink } from 'lucide-react';
import { ATA_CHECKED_ON, ATA_SECTIONS, ATA_SOURCES, ATA_STATES, COMPARE, EXAM_CARDS, PROCESS_STEPS } from '../ataContent';
import { CARD, HEADING, InfoSection, SourceLinks } from './infoParts';

export default function AtaExamInfo({ isDe, onPractice }) {
  const pick = ([tr, de]) => (isDe ? de : tr);
  return (
    <div className="space-y-4">
      <div className="px-1">
        <h2 className="text-base font-bold text-slate-100">{isDe ? 'So läuft die Kenntnisprüfung für ATA' : 'ATA Kenntnisprüfung nasıl işliyor?'}</h2>
        <p className="mt-1 text-xs leading-relaxed text-slate-400">
          {isDe
            ? 'Die Regeln stehen in einer Bundesverordnung und gelten in allen 16 Ländern. Umfang und Inhalte Ihrer Prüfung stehen in Ihrem Feststellungsbescheid.'
            : 'Sınav kuralları federal yönetmelikte yazar ve 16 eyalette de geçerlidir. Senin sınavının kapsamı Feststellungsbescheid’ında yazar.'}
        </p>
      </div>

      <div className="grid items-start gap-4 lg:grid-cols-2">
        {EXAM_CARDS.map((exam) => (
          <section key={exam.id} className={CARD}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className={HEADING}>{pick(exam.title)}</h2>
              <button type="button" onClick={() => onPractice(exam.id)} className="rounded-xl bg-teal-600 px-4 py-2 text-xs font-bold text-white hover:bg-teal-500">
                {isDe ? 'Jetzt üben' : 'Pratik yap'}
              </button>
            </div>
            <dl className="mt-3 divide-y divide-slate-800 border-y border-slate-800">
              {exam.facts.map(([label, value]) => (
                <div key={label[1]} className="flex justify-between gap-4 py-2 text-xs">
                  <dt className="shrink-0 text-slate-400">{pick(label)}</dt>
                  <dd className="text-end font-bold text-slate-100">{pick(value)}</dd>
                </div>
              ))}
            </dl>
            <ul className="mt-3 list-disc space-y-2 ps-4 text-xs leading-relaxed text-slate-300">
              {exam.points.map((point) => <li key={point[1]}>{pick(point)}</li>)}
            </ul>
            <SourceLinks sources={ATA_SOURCES} ids={['rules']} />
          </section>
        ))}
      </div>

      <section className={CARD}>
        <h2 className={HEADING}>{isDe ? 'Der Weg zur Anerkennung in 7 Schritten' : '7 adımda denklik süreci'}</h2>
        <ol className="mt-3 divide-y divide-slate-800">
          {PROCESS_STEPS.map(([title, text], index) => (
            <li key={title[1]} className="flex gap-4 py-3 text-xs">
              <span className="w-4 shrink-0 font-bold text-teal-300">{index + 1}</span>
              <div className="min-w-0">
                <p className="font-semibold text-slate-100">{pick(title)}</p>
                <p className="mt-0.5 leading-relaxed text-slate-400">{pick(text)}</p>
              </div>
            </li>
          ))}
        </ol>
        <SourceLinks sources={ATA_SOURCES} ids={['law', 'rules', 'faq']} />
      </section>

      <section className={CARD}>
        <h2 className={HEADING}>{isDe ? 'Prüfung oder Lehrgang?' : 'Sınav mı, kurs mu?'}</h2>
        <table className="mt-3 block text-xs">
          <thead className="block">
            <tr lang="de" translate="no" className="grid grid-cols-2 gap-x-3 sm:grid-cols-[1fr_2fr_2fr] text-teal-300">
              <td className="hidden sm:block" />
              {COMPARE.columns.map((name) => <th key={name} scope="col" className="pb-2 text-start font-bold">{name}</th>)}
            </tr>
          </thead>
          <tbody className="block divide-y divide-slate-800 border-t border-slate-800">
            {COMPARE.rows.map(([label, exam, course]) => (
              <tr key={label[1]} className="grid grid-cols-2 gap-x-3 sm:grid-cols-[1fr_2fr_2fr] gap-y-1 py-2.5">
                <th scope="row" className="col-span-2 text-start font-normal text-slate-400 sm:col-span-1">{pick(label)}</th>
                <td className="min-w-0 break-words text-slate-200">{pick(exam)}</td>
                <td className="min-w-0 break-words text-slate-200">{pick(course)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <SourceLinks sources={ATA_SOURCES} ids={['law', 'rules', 'brandenburg']} />
      </section>

      <div className="grid items-start gap-4 lg:grid-cols-2">
        {ATA_SECTIONS.map((section) => <InfoSection key={section.title[1]} section={section} sources={ATA_SOURCES} pick={pick} />)}
      </div>

      <section className={CARD}>
        <h2 className={HEADING}>{isDe ? 'Zuständige Stellen in allen 16 Ländern' : '16 eyaletin denklik makamları'}</h2>
        <p className="mt-1 text-xs leading-relaxed text-slate-400">
          {isDe ? 'Die Gebühren betreffen den Antrag. Prüfung, Lehrgang und Übersetzungen kosten extra.' : 'Ücretler başvuru içindir. Sınav, kurs ve çeviri masrafları ayrıdır.'}
        </p>
        <ul className="mt-3 divide-y divide-slate-800 border-t border-slate-800">
          {ATA_STATES.map((state) => (
            <li key={state.name} className="grid gap-x-4 gap-y-1 py-3 text-xs sm:grid-cols-[13rem_1fr]">
              <div>
                <p className="font-bold text-slate-100">{state.name}{state.excerpt && ' *'}</p>
                <a href={state.url} target="_blank" rel="noreferrer" lang="de" className="text-[11px] text-teal-300 hover:underline">
                  {state.office} <ExternalLink className="inline w-3 h-3" />
                </a>
              </div>
              <div className="min-w-0">
                <p className={state.fee ? 'font-semibold text-slate-200' : 'text-slate-500'}>
                  {state.fee ? pick(state.fee) : (isDe ? 'Gebühr nicht gefunden' : 'Ücret bilgisi bulunamadı')}
                </p>
                <p className="mt-0.5 leading-relaxed text-slate-400">{pick(state.note)}</p>
              </div>
            </li>
          ))}
        </ul>
        <p className="mt-4 text-[11px] leading-relaxed text-slate-400">
          {isDe
            ? `Geprüft am ${ATA_CHECKED_ON}. * Nur über Suchauszüge der offiziellen Seite geprüft, bitte im Link gegenlesen. Das ATA-OTA-G wurde im Juli 2026 zuletzt geändert. Was genau geändert wurde, konnten wir nicht einsehen. Dies ist keine Behördenseite: Verbindlich sind Ihr Bescheid und die Auskunft der Behörde.`
            : `Kontrol ${ATA_CHECKED_ON}. * Resmi sayfa doğrudan açılamadı, bilgi arama özetinden alındı; linkten doğrula. ATA yasası en son Temmuz 2026’da değişti, değişikliğin ayrıntısına ulaşamadık. Burası resmi bir site değildir: Bescheid’ın ve makamın cevabı esastır.`}
        </p>
      </section>
    </div>
  );
}
