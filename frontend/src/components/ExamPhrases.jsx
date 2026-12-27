import React, { useEffect, useState } from 'react';
import { BookOpen, ChevronDown } from 'lucide-react';

const COLUMN = { tr: 2, en: 3, fa: 4, ar: 5 };

/** Sınav sırasında açılabilen kalıp kitabı. step değişince o adıma uyan grup öne gelir. */
export default function ExamPhrases({ exam, step, lang }) {
  const isDe = lang === 'de';
  const [open, setOpen] = useState(false);
  const [data, setData] = useState(null);
  const [failed, setFailed] = useState(false);
  const [picked, setPicked] = useState(null); // { step, id }

  useEffect(() => {
    if (!open || data) return;
    import('../examPhrases').then(setData, () => setFailed(true));
  }, [open, data]);

  const toggle = () => {
    setFailed(false);
    setOpen(!open);
  };
  const groups = data?.EXAM_PHRASES[exam] || [];
  const wanted = picked?.step === step ? picked.id : data?.GROUP_FOR_STEP[step];
  const group = groups.find((g) => g.id === wanted) || groups[0];

  return (
    <section className="rounded-2xl bg-slate-900/90 border border-slate-800">
      <button type="button" onClick={toggle} aria-expanded={open}
        className="w-full flex items-center justify-between gap-3 px-4 py-3 text-start">
        <span className="flex items-center gap-2 text-sm font-bold text-slate-100">
          <BookOpen className="w-4 h-4 text-teal-400 shrink-0" />
          <span>{isDe ? 'Redemittel' : 'Kalıplar'}</span>
        </span>
        <ChevronDown className={`w-4 h-4 text-slate-400 shrink-0 transition-transform ${open ? 'rotate-180' : ''}`} />
      </button>

      {open && !group && (
        <p role="status" className="px-4 pb-4 text-xs text-slate-400">
          {failed ? 'Bu bölüm gösterilemedi.' : 'Yükleniyor...'}
        </p>
      )}

      {open && group && (
        <div className="border-t border-slate-800 p-4 space-y-4">
          <p translate="no" className="text-xs text-slate-400">{data.PHRASE_NOTE[exam][lang]}</p>
          <div className="flex flex-wrap gap-1.5">
            {groups.map((g) => (
              <button key={g.id} type="button" translate="no" aria-pressed={g === group}
                onClick={() => setPicked({ step, id: g.id })}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
                  g === group ? 'bg-teal-500/20 border-teal-500/50 text-teal-300'
                    : 'bg-slate-950/70 border-slate-800 text-slate-400 hover:text-slate-200'}`}>
                {g.title[lang]}
              </button>
            ))}
          </div>
          <ul className="grid lg:grid-cols-2 gap-x-8 divide-y divide-slate-800 lg:divide-y-0">
            {group.items.map((item) => (
              <li key={item[0]} className="py-3 space-y-1 lg:border-b lg:border-slate-800">
                <p translate="no" lang="de" dir="ltr" className="text-sm font-semibold text-slate-100 leading-relaxed text-start">{item[0]}</p>
                {item[1] && (
                  <p dir="ltr" className="text-xs text-slate-300 leading-relaxed">
                    <span translate="no" className="text-amber-300 font-semibold">Umgangssprache: </span>
                    <span translate="no" lang="de">{item[1]}</span>
                  </p>
                )}
                {!isDe && <p translate="no" className="text-xs text-slate-400 leading-relaxed">{item[COLUMN[lang]]}</p>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
