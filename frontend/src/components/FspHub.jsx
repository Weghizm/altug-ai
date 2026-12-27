import React, { useState } from 'react';
import { BookOpen, CircleAlert, ExternalLink, Info, MessagesSquare } from 'lucide-react';
import { CHECKED_ON, EXAM_PARTS, INFO_SECTIONS, KEY_FACTS, PHRASES, PLAIN_TERMS, SCORE_TABLE, SOURCES } from '../fspContent';
import { RULES, STATES } from '../fspStates';
import FspPractice from './FspPractice';
import { useDraft } from '../useDraft';

const CARD = 'rounded-2xl bg-slate-900 border border-slate-800 p-4 sm:p-5';
const HEADING = 'text-sm font-bold text-slate-100';

function SourceLinks({ ids }) {
  return (
    <p className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[11px]">
      {ids.map((id) => (
        <a key={id} href={SOURCES[id].url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-teal-300 hover:underline">
          {SOURCES[id].label}<ExternalLink className="w-3 h-3" />
        </a>
      ))}
    </p>
  );
}

function ScoreTable({ title, table, isDe }) {
  return (
    <table className="w-full text-xs">
      <caption className="pb-2 text-start font-bold text-slate-200">{title}</caption>
      <tbody lang="de" className="divide-y divide-slate-800 text-slate-300">
        {table.rows.map(([name, points]) => (
          <tr key={name}><td className="py-1.5 pe-3">{name}</td><td className="py-1.5 text-end font-semibold">{points}</td></tr>
        ))}
      </tbody>
      <tfoot>
        <tr className="border-t border-slate-600 font-bold text-slate-100">
          <td className="py-2 pe-3">{isDe ? `Bestanden ab ${table.pass}` : `Geçme sınırı ${table.pass}`}</td>
          <td className="py-2 text-end">{table.total}</td>
        </tr>
      </tfoot>
    </table>
  );
}

function StateRules({ isDe }) {
  const pick = ([tr, de]) => (isDe ? de : tr);
  return (
    <section className={CARD}>
      <h2 className={HEADING}>{isDe ? 'Wer muss die FSP ablegen? Alle 16 Bundesländer' : 'Kimler girmek zorunda? 16 eyaletin tamamı'}</h2>
      <p className="mt-1 text-xs leading-relaxed text-slate-400">
        {isDe
          ? 'Es zählt das Land, in dem Sie die Anerkennung beantragen. Die Angaben gelten für ATA, nicht für Pflege oder Ärzte.'
          : 'Tanınma başvurunu hangi eyalete yapıyorsan onun kuralı geçerli. Bilgiler ATA içindir, Pflege ve doktorlar için farklıdır.'}
      </p>
      {Object.entries(RULES).map(([id, rule]) => {
        const states = STATES.filter((state) => state.rule === id);
        return (
          <div key={id} className="mt-5">
            <h3 className={`text-sm font-bold ${rule.tone}`}>{pick(rule.title)} ({states.length})</h3>
            <p className="mt-0.5 text-xs text-slate-400">{pick(rule.text)}</p>
            <ul className="mt-2 divide-y divide-slate-800 border-t border-slate-800">
              {states.map((state) => (
                <li key={state.name} className="grid gap-x-4 gap-y-1 py-2.5 text-xs sm:grid-cols-[12rem_1fr_auto]">
                  <span className="font-bold text-slate-100">{state.name}{state.excerpt && ' *'}</span>
                  <span className="leading-relaxed text-slate-300">{pick(state.note)}</span>
                  <a href={state.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-[11px] text-teal-300 hover:underline sm:justify-self-end">
                    {state.office}{state.stand && `, ${state.stand}`}<ExternalLink className="w-3 h-3 shrink-0" />
                  </a>
                </li>
              ))}
            </ul>
          </div>
        );
      })}
      <p className="mt-4 text-[11px] leading-relaxed text-slate-400">
        {isDe
          ? `Geprüft am ${CHECKED_ON}. * Nur über Suchauszüge der offiziellen Seite geprüft, bitte im Link gegenlesen. Regeln können sich ändern: Lassen Sie sich den Nachweis vorab von der Behörde bestätigen.`
          : `Kontrol ${CHECKED_ON}. * Resmi sayfa doğrudan açılamadı, bilgi arama özetinden alındı; linkten doğrula. Kurallar değişebilir, sınava para ödemeden önce makamdan yazılı onay al.`}
      </p>
    </section>
  );
}

// Fareyle üzerine gelince, telefonda dokununca açılır. Konumu saran karta göredir.
function Notice({ label, items }) {
  const [open, setOpen] = useState(false);
  const hover = (value) => (event) => { if (event.pointerType === 'mouse') setOpen(value); };
  return (
    <>
      <button type="button" aria-label={label} aria-expanded={open} aria-describedby={open ? 'fsp-notice' : undefined}
        onPointerEnter={hover(true)} onPointerLeave={hover(false)} onBlur={() => setOpen(false)}
        onClick={(event) => { const isMouse = event.nativeEvent.pointerType === 'mouse'; setOpen((o) => isMouse || !o); }}
        onKeyDown={(event) => { if (event.key === 'Escape') setOpen(false); }}
        className="-m-2 p-2 text-amber-300 hover:text-amber-200">
        <CircleAlert className="w-4 h-4" />
      </button>
      {open && (
        <div id="fsp-notice" role="tooltip" className="absolute inset-x-0 top-full z-20 mt-2 rounded-xl border border-amber-500/40 bg-slate-950 p-3 shadow-xl">
          <ul className="list-disc space-y-1.5 ps-4 text-xs font-normal leading-relaxed text-slate-200">
            {items.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </div>
      )}
    </>
  );
}

function ExamInfo({ isDe, onPractice }) {
  const pick = ([tr, de]) => (isDe ? de : tr);
  return (
    <div className="space-y-4">
      <StateRules isDe={isDe} />

      <div className="pt-4">
        <h2 className="text-base font-bold text-slate-100">{isDe ? 'Die FSP in Bayern' : 'Bayern’deki FSP sınavı'}</h2>
        <p className="mt-0.5 text-xs text-slate-400">
          {isDe ? 'Ablauf, Punkte und Anmeldung gelten nur für das Bayerische Landesamt für Pflege (LfP).' : 'Aşağıdaki yapı, puan ve kayıt bilgileri yalnızca Bayerisches Landesamt für Pflege (LfP) için geçerlidir.'}
        </p>
      </div>
      <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {KEY_FACTS.map(([label, value, notes]) => (
          <div key={label[1]} className={`relative ${CARD}`}>
            <dt className="flex items-center justify-between gap-2 text-[11px] text-slate-400">
              {pick(label)}
              {notes && <Notice label={isDe ? 'Hinweise zum Prüfungsort' : 'Sınav yeri uyarıları'} items={notes.map(pick)} />}
            </dt>
            <dd className="mt-1 text-sm font-bold text-slate-100">{pick(value)}</dd>
          </div>
        ))}
      </dl>

      <section className={CARD}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className={HEADING}>{isDe ? 'Aufbau der Prüfung' : 'Sınavın yapısı'}</h2>
          <button type="button" onClick={onPractice} className="rounded-xl bg-teal-600 px-4 py-2 text-xs font-bold text-white hover:bg-teal-500">
            {isDe ? 'Jetzt üben' : 'Pratik yap'}
          </button>
        </div>
        <ul className="mt-3 divide-y divide-slate-800">
          {EXAM_PARTS.map((part) => (
            <li key={part.id} className="flex gap-4 py-3 text-xs">
              <span className="w-14 shrink-0 font-bold text-teal-300">{part.short}</span>
              <div className="min-w-0 flex-1">
                <p lang="de" className="font-semibold text-slate-200">{part.name}</p>
                <p className="mt-0.5 text-slate-400">{pick(part.text)}</p>
              </div>
              <span className="shrink-0 text-slate-300">{part.minutes} {isDe ? 'Min.' : 'dk'}</span>
            </li>
          ))}
        </ul>
        <SourceLinks ids={['page', 'example']} />
      </section>

      <section className={CARD}>
        <h2 className={HEADING}>{isDe ? 'Punkteverteilung' : 'Puan dağılımı'}</h2>
        <div className="mt-3 grid items-start gap-6 md:grid-cols-2">
          <ScoreTable title={isDe ? 'Mündlich' : 'Sözlü'} table={SCORE_TABLE.oral} isDe={isDe} />
          <ScoreTable title={isDe ? 'Schriftlich' : 'Yazılı'} table={SCORE_TABLE.written} isDe={isDe} />
        </div>
        <SourceLinks ids={['criteria']} />
      </section>

      <div className="grid items-start gap-4 lg:grid-cols-2">
        {INFO_SECTIONS.map((section) => {
          const List = section.steps ? 'ol' : 'ul';
          return (
            <section key={section.title[1]} className={CARD}>
              <h2 className={HEADING}>{pick(section.title)}</h2>
              <List className={`mt-3 space-y-2 ps-4 text-xs leading-relaxed text-slate-300 ${section.steps ? 'list-decimal' : 'list-disc'}`}>
                {section.items.map((item) => <li key={item[1]} className="break-words">{pick(item)}</li>)}
              </List>
              <SourceLinks ids={section.sources} />
            </section>
          );
        })}
        <section className={CARD}>
          <h2 className={HEADING}>{isDe ? 'Offizielle Dokumente' : 'Resmi belgeler'}</h2>
          <ul className="mt-3 space-y-2 text-xs">
            {Object.values(SOURCES).map((source) => (
              <li key={source.url} className="flex flex-wrap justify-between gap-x-3">
                <a href={source.url} target="_blank" rel="noreferrer" className="text-teal-300 hover:underline">{source.label}</a>
                <span className="text-slate-500">Stand {source.stand}</span>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-[11px] text-slate-400">
            {isDe
              ? `Zuletzt geprüft am ${CHECKED_ON}. Vor der Anmeldung bitte die LfP-Seite ansehen.`
              : `Son kontrol ${CHECKED_ON}. Kayıttan önce LfP sayfasına tekrar bak.`}
          </p>
        </section>
      </div>
    </div>
  );
}

function PhraseBook({ isDe }) {
  return (
    <div className="space-y-4">
      {EXAM_PARTS.map((part) => (
        <section key={part.id} className={CARD}>
          <h2 lang="de" className={HEADING}>{part.short}: {part.name}</h2>
          <ul className="mt-3 divide-y divide-slate-800">
            {PHRASES[part.id].map(([de, tr]) => (
              <li key={de} className="py-2.5">
                <p lang="de" className="text-sm text-slate-100">{de}</p>
                {!isDe && <p className="mt-0.5 text-xs text-slate-400">{tr}</p>}
              </li>
            ))}
          </ul>
        </section>
      ))}
      <section className={CARD}>
        <h2 className={HEADING}>{isDe ? 'Fachbegriffe patientengerecht erklären' : 'Terimleri hastaya anlatma'}</h2>
        <ul className="mt-3 divide-y divide-slate-800">
          {PLAIN_TERMS.map(([term, plain, tr]) => (
            <li key={term} className="grid gap-x-4 py-2.5 text-xs sm:grid-cols-[14rem_1fr]">
              <span lang="de" className="font-bold text-slate-100">{term}</span>
              <span className="text-slate-300"><span lang="de">{plain}</span>{!isDe && <span className="text-slate-500"> · {tr}</span>}</span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

export default function FspHub({ lang = 'tr', aiPayload, ensureKey }) {
  const isDe = lang === 'de';
  const [section, setSection] = useDraft('fsp:bolum', 'info');
  const [practiceOpened, setPracticeOpened] = useState(section === 'practice');

  const sections = [
    { id: 'info', icon: Info, label: isDe ? 'Prüfungsinfo' : 'Sınav Bilgisi' },
    { id: 'practice', icon: MessagesSquare, label: isDe ? 'Üben' : 'Pratik Yap' },
    { id: 'phrases', icon: BookOpen, label: isDe ? 'Redemittel' : 'Kalıplar' },
  ];

  const open = (id) => {
    setSection(id);
    if (id === 'practice') setPracticeOpened(true);
  };

  return (
    <div className="space-y-4">
      <nav aria-label={isDe ? 'FSP-Bereiche' : 'FSP bölümleri'} className="no-print flex gap-5 border-b border-slate-800 px-1">
        {sections.map(({ id, icon: Icon, label }) => (
          <button key={id} type="button" onClick={() => open(id)} aria-current={section === id ? 'page' : undefined}
            className={`-mb-px inline-flex items-center gap-1.5 border-b-2 py-2.5 text-xs font-semibold transition-colors ${
              section === id ? 'border-teal-400 text-teal-300' : 'border-transparent text-slate-400 hover:text-slate-100'
            }`}>
            <Icon className="w-3.5 h-3.5 shrink-0" />{label}
          </button>
        ))}
      </nav>

      {section === 'info' && <ExamInfo isDe={isDe} onPractice={() => open('practice')} />}
      {practiceOpened && (
        <div className={section === 'practice' ? '' : 'hidden'}>
          <FspPractice lang={lang} aiPayload={aiPayload} ensureKey={ensureKey} />
        </div>
      )}
      {section === 'phrases' && <PhraseBook isDe={isDe} />}
    </div>
  );
}
