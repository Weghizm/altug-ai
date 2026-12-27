import React, { useEffect, useRef, useState } from 'react';
import { CheckCircle2, Circle, Loader2, Mic, MicOff, RotateCcw, Send, Sparkles, Volume2 } from 'lucide-react';
import { apiFetch } from '../api';
import { useDraft } from '../useDraft';
import { EXAM_PARTS, OFFICIAL_EXAMPLES, PHRASES } from '../fspContent';

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const PRIMARY = 'inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-500 text-white text-xs font-bold disabled:opacity-50';
const SECONDARY = 'inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl border border-slate-700 bg-slate-950 hover:border-slate-500 text-slate-200 text-xs font-semibold disabled:opacity-50';
const CARD = 'rounded-2xl bg-slate-900 border border-slate-800 p-4 sm:p-5';

const speak = (text) => {
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = 'de-DE';
  window.speechSynthesis.speak(utterance);
};

const clock = (seconds) => {
  const rest = Math.abs(seconds);
  return `${seconds < 0 ? '+' : ''}${Math.floor(rest / 60)}:${String(rest % 60).padStart(2, '0')}`;
};

function Timer({ endsAt, stoppedAt, isDe }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (stoppedAt) return undefined;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [stoppedAt]);
  const left = Math.ceil((endsAt - (stoppedAt || now)) / 1000);
  return (
    <span className={`font-mono text-sm font-bold ${left < 0 ? 'text-rose-300' : left < 120 ? 'text-amber-300' : 'text-slate-200'}`}>
      {clock(left)}{left < 0 && <span className="ms-1 font-sans text-[11px]">{isDe ? 'überzogen' : 'süre aşımı'}</span>}
    </span>
  );
}

// Tarayıcının Almanca dikte özelliği. Desteklenmiyorsa düğme gösterilmez.
function DictateButton({ onText, disabled, isDe }) {
  const [active, setActive] = useState(false);
  const recognition = useRef(null);
  const handler = useRef(onText);
  useEffect(() => { handler.current = onText; });
  useEffect(() => () => recognition.current?.abort(), []);
  useEffect(() => { if (disabled) recognition.current?.stop(); }, [disabled]);
  if (!Recognition) return null;

  const toggle = () => {
    if (active) { recognition.current.stop(); return; }
    const next = new Recognition();
    next.lang = 'de-DE';
    next.continuous = true;
    next.onresult = (event) => {
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        if (event.results[i].isFinal) handler.current(event.results[i][0].transcript.trim());
      }
    };
    next.onend = () => setActive(false);
    recognition.current = next;
    try { next.start(); setActive(true); } catch { setActive(false); }
  };
  const Icon = active ? MicOff : Mic;
  return (
    <button type="button" onClick={toggle} disabled={disabled} aria-pressed={active}
      className={active ? `${PRIMARY} !bg-rose-600` : SECONDARY}>
      <Icon className="w-4 h-4" />{active ? (isDe ? 'Stopp' : 'Durdur') : (isDe ? 'Sprechen' : 'Konuş')}
    </button>
  );
}

function Result({ result, part, isDe }) {
  return (
    <div className="space-y-4">
      <div className={CARD}>
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h3 className="text-sm font-bold text-slate-100">{isDe ? 'Übungsergebnis' : 'Alıştırma sonucu'}</h3>
            <p className={`mt-1 text-2xl font-black ${result.reached ? 'text-emerald-300' : 'text-amber-300'}`}>
              {result.points} / {result.max} <span className="text-base">({isDe ? `${result.percent} %` : `%${result.percent}`})</span>
            </p>
          </div>
          <span className={`text-xs font-bold ${result.reached ? 'text-emerald-300' : 'text-amber-300'}`}>
            {result.reached ? (isDe ? '60-%-Marke erreicht' : '%60 sınırına ulaştın') : (isDe ? 'Unter der 60-%-Marke' : '%60 sınırının altında')}
          </span>
        </div>
        <p className="mt-2 text-xs text-slate-400">
          {isDe ? 'KI-Einschätzung, kein offizielles Ergebnis.' : 'Yapay zeka tahminidir, resmi sonuç değildir.'}
          {part !== 't3' && (isDe
            ? ' Aussprache und Flüssigkeit (10 Punkte) werden hier nicht bewertet.'
            : ' Telaffuz ve akıcılık (10 puan) burada ölçülmez.')}
        </p>
        <ul className="mt-4 divide-y divide-slate-800">
          {result.criteria.map((c) => (
            <li key={c.id} className="py-3 text-xs">
              <div className="flex justify-between gap-3 font-semibold text-slate-200">
                <span lang="de">{c.name}</span>
                <span className="shrink-0">{c.grade} · {c.points}/{c.max}</span>
              </div>
              {c.comment && <p className="mt-1 text-slate-400">{c.comment}</p>}
            </li>
          ))}
        </ul>
      </div>

      {result.corrections.length > 0 && (
        <div className={CARD}>
          <h3 className="text-sm font-bold text-slate-100">{isDe ? 'Korrekturen' : 'Düzeltmeler'}</h3>
          <ul className="mt-3 space-y-3 text-xs">
            {result.corrections.map((c, i) => (
              <li key={i}>
                <p lang="de" className="text-rose-300 line-through decoration-rose-500/60">{c.original}</p>
                <p lang="de" className="font-semibold text-emerald-300">{c.better}</p>
                {c.why && <p className="mt-0.5 text-slate-400">{c.why}</p>}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {[[isDe ? 'Das war gut' : 'İyi olanlar', result.strengths], [isDe ? 'Als Nächstes üben' : 'Üzerinde çalış', result.improvements]]
          .filter(([, items]) => items.length > 0)
          .map(([title, items]) => (
            <div key={title} className={CARD}>
              <h3 className="text-sm font-bold text-slate-100">{title}</h3>
              <ul className="mt-2 list-disc space-y-1 ps-4 text-xs text-slate-300">{items.map((item, i) => <li key={i}>{item}</li>)}</ul>
            </div>
          ))}
      </div>

      {result.model_answer && (
        <details className={CARD}>
          <summary className="cursor-pointer text-sm font-bold text-slate-100">{isDe ? 'Musterlösung' : 'Örnek cevap'}</summary>
          <p lang="de" className="mt-3 whitespace-pre-wrap text-sm leading-relaxed text-slate-300">{result.model_answer}</p>
        </details>
      )}
    </div>
  );
}

function PartPractice({ part, lang, aiPayload, ensureKey }) {
  const isDe = lang === 'de';
  const isWritten = part.id === 't3';
  const [scenario, setScenario] = useDraft(`fsp:${part.id}:scenario`, OFFICIAL_EXAMPLES[part.id]);
  const [isOfficial, setIsOfficial] = useDraft(`fsp:${part.id}:isOfficial`, true);
  const [run, setRun] = useDraft(`fsp:${part.id}:run`, null); // { endsAt, stoppedAt }
  const [messages, setMessages] = useDraft(`fsp:${part.id}:messages`, []);
  const [draft, setDraft] = useDraft(`fsp:${part.id}:draft`, '');
  const [busy, setBusy] = useState(''); // 'scenario' | 'reply' | 'evaluate'
  const [error, setError] = useState('');
  const [result, setResult] = useDraft(`fsp:${part.id}:result`, null);

  const reset = () => {
    setRun(null);
    setMessages([]);
    setDraft('');
    setResult(null);
    setError('');
  };

  const request = async (kind, path, body) => {
    setBusy(kind);
    setError('');
    try {
      const res = await apiFetch(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ part: part.id, ...body, ...aiPayload }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : '');
      return data;
    } catch (err) {
      setError((err instanceof TypeError ? '' : err.message)
        || (isDe ? 'Das hat nicht geklappt. Bitte erneut versuchen.' : 'İşlem tamamlanamadı. Tekrar deneyin.'));
      return null;
    } finally {
      setBusy('');
    }
  };

  const newScenario = async () => {
    if (!ensureKey()) return;
    const data = await request('scenario', '/api/fsp/scenario', {});
    if (!data) return;
    reset();
    setScenario(data.scenario);
    setIsOfficial(false);
  };

  const start = () => {
    if (!ensureKey()) return;
    reset();
    if (!isWritten && scenario.opening) setMessages([{ role: 'partner', text: scenario.opening }]);
    setRun({ endsAt: Date.now() + part.minutes * 60000, stoppedAt: null });
  };

  const send = async () => {
    const text = draft.trim();
    if (!text || busy || !ensureKey()) return;
    const next = [...messages, { role: 'user', text }];
    setMessages(next);
    setDraft('');
    const data = await request('reply', '/api/fsp/reply', { scenario, messages: next });
    if (data) {
      setMessages([...next, { role: 'partner', text: data.reply }]);
    } else {
      // Yazılan cümle kaybolmasın.
      setMessages(messages);
      setDraft(text);
    }
  };

  const finish = async () => {
    if (!ensureKey()) return;
    const text = draft.trim();
    const all = text ? [...messages, { role: 'user', text }] : messages;
    const stoppedAt = Date.now();
    const data = await request('evaluate', '/api/fsp/evaluate', { scenario, messages: all, language: lang });
    if (!data) return;
    setMessages(all);
    if (!isWritten) setDraft('');
    setRun((r) => ({ ...r, stoppedAt }));
    setResult(data.result);
  };

  const words = draft.trim() ? draft.trim().split(/\s+/).length : 0;
  const hasAnswer = Boolean(draft.trim()) || messages.some((m) => m.role === 'user');
  const doneTasks = result?.tasks || [];

  return (
    <div className="space-y-4">
      <div className={CARD}>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="text-[11px] font-semibold text-teal-300">
              {isOfficial
                ? (isDe ? 'Nach der offiziellen Beispielprüfung' : 'Resmi örnek sınavdan uyarlandı')
                : (isDe ? 'Neues Übungsszenario (KI)' : 'Yeni alıştırma senaryosu (yapay zeka)')}
            </p>
            <h2 lang="de" className="mt-0.5 text-base font-bold text-slate-100">{scenario.title}</h2>
          </div>
          {run && <Timer key={run.endsAt} endsAt={run.endsAt} stoppedAt={run.stoppedAt} isDe={isDe} />}
        </div>
        <p lang="de" className="mt-3 text-sm text-slate-300">{scenario.situation}</p>
        {scenario.facts.length > 0 && (
          <ul lang="de" className="mt-3 grid gap-x-6 gap-y-1 text-xs text-slate-300 sm:grid-cols-2">
            {scenario.facts.map((fact, i) => <li key={i}>{fact}</li>)}
          </ul>
        )}
        <h3 className="mt-4 text-xs font-bold text-slate-200">{isDe ? 'Aufgaben' : 'Görevler'}</h3>
        <ol lang="de" className="mt-1.5 list-decimal space-y-1 ps-4 text-xs text-slate-300">
          {scenario.tasks.map((task, i) => <li key={i}>{task}</li>)}
        </ol>
        <details className="mt-4 text-xs">
          <summary className="cursor-pointer font-semibold text-teal-300">{isDe ? 'Hilfreiche Sätze' : 'Yardımcı kalıplar'}</summary>
          <ul lang="de" className="mt-2 space-y-1 text-slate-300">{PHRASES[part.id].map(([de]) => <li key={de}>{de}</li>)}</ul>
        </details>
        <div className="mt-4 flex flex-wrap gap-2">
          {!run && (
            <button type="button" onClick={start} disabled={Boolean(busy)} className={PRIMARY}>
              {isDe ? `Starten (${part.minutes} Min.)` : `Başla (${part.minutes} dk)`}
            </button>
          )}
          {run && (
            <button type="button" onClick={reset} disabled={Boolean(busy)} className={SECONDARY}>
              <RotateCcw className="w-3.5 h-3.5" />{isDe ? 'Von vorn' : 'Baştan başla'}
            </button>
          )}
          {(!run || result) && (
            <button type="button" onClick={newScenario} disabled={Boolean(busy)} className={SECONDARY}>
              {busy === 'scenario' ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
              {isDe ? 'Neues Szenario' : 'Yeni senaryo üret'}
            </button>
          )}
          {!isOfficial && (!run || result) && (
            <button type="button" disabled={Boolean(busy)} className={SECONDARY}
              onClick={() => { reset(); setScenario(OFFICIAL_EXAMPLES[part.id]); setIsOfficial(true); }}>
              {isDe ? 'Offizielles Beispiel' : 'Resmi örneğe dön'}
            </button>
          )}
        </div>
      </div>

      {run && !isWritten && (
        <div className={CARD}>
          <ul lang="de" aria-live="polite" className="space-y-3">
            {messages.map((m, i) => (
              <li key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                <div className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-sm ${m.role === 'user' ? 'bg-teal-700 text-white' : 'bg-slate-800 text-slate-100'}`}>
                  <span className="whitespace-pre-wrap break-words">{m.text}</span>
                  {m.role === 'partner' && 'speechSynthesis' in window && (
                    <button type="button" onClick={() => speak(m.text)} aria-label={isDe ? 'Vorlesen' : 'Sesli oku'}
                      className="ms-2 inline-flex align-middle text-slate-400 hover:text-white"><Volume2 className="w-4 h-4" /></button>
                  )}
                </div>
              </li>
            ))}
            {busy === 'reply' && <li><Loader2 className="w-4 h-4 animate-spin text-slate-400" /></li>}
          </ul>
        </div>
      )}

      {run && (isWritten || !result) && (
        <div className={CARD}>
          <label htmlFor={`fsp-${part.id}`} className="text-xs font-bold text-slate-200">
            {isWritten ? (isDe ? 'Ihr Text' : 'Metnin (Almanca)') : (isDe ? 'Ihre Antwort' : 'Cevabın (Almanca)')}
          </label>
          <textarea
            id={`fsp-${part.id}`} lang="de" value={draft} readOnly={Boolean(result)} spellCheck={false} maxLength={5000}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (!isWritten && e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(); }
            }}
            rows={isWritten ? 12 : 3}
            className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-slate-100 focus:border-teal-500 focus:outline-none"
          />
          {!result && (
            <div className="mt-2 flex flex-wrap items-center gap-2">
              {isWritten
                ? <span className="me-auto text-xs text-slate-400">{words} {isDe ? 'Wörter' : 'kelime'}</span>
                : (
                  <>
                    <button type="button" onClick={send} disabled={Boolean(busy) || !draft.trim()} className={PRIMARY}>
                      <Send className="w-3.5 h-3.5" />{isDe ? 'Senden' : 'Gönder'}
                    </button>
                    <DictateButton disabled={Boolean(busy)} isDe={isDe}
                      onText={(text) => setDraft((d) => (d.trim() ? `${d.trim()} ${text}` : text))} />
                  </>
                )}
              <button type="button" onClick={finish} disabled={Boolean(busy) || !hasAnswer}
                className={isWritten ? PRIMARY : `${SECONDARY} sm:ms-auto`}>
                {busy === 'evaluate' && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                {isDe ? 'Beenden und bewerten' : 'Bitir ve değerlendir'}
              </button>
            </div>
          )}
        </div>
      )}

      {error && <p role="alert" className="rounded-2xl border border-rose-800 bg-rose-950/40 px-4 py-3 text-xs text-rose-200">{error}</p>}

      {result && doneTasks.length > 0 && (
        <ul lang="de" className={`${CARD} space-y-1.5 text-xs`}>
          {doneTasks.map((t, i) => (
            <li key={i} className={`flex gap-2 ${t.done ? 'text-slate-200' : 'text-amber-300'}`}>
              {t.done ? <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-400" /> : <Circle className="w-4 h-4 shrink-0" />}
              <span>{t.task}{!t.done && (isDe ? ' (offen)' : ' (eksik)')}</span>
            </li>
          ))}
        </ul>
      )}
      {result && <Result result={result} part={part.id} isDe={isDe} />}
    </div>
  );
}

export default function FspPractice({ lang, aiPayload, ensureKey }) {
  const isDe = lang === 'de';
  const [active, setActive] = useDraft('fsp:active', 't1');
  const [opened, setOpened] = useState({ [active]: true });

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
        {EXAM_PARTS.map((part) => (
          <button key={part.id} type="button" aria-pressed={active === part.id}
            onClick={() => { setActive(part.id); setOpened((o) => ({ ...o, [part.id]: true })); }}
            className={`rounded-xl border px-3 py-2.5 text-start ${active === part.id ? 'border-teal-500 bg-teal-500/10' : 'border-slate-800 bg-slate-900 hover:border-slate-600'}`}>
            <span className="block text-xs font-bold text-slate-100">{part.short} · {part.minutes} {isDe ? 'Min.' : 'dk'}</span>
            <span lang="de" className="mt-0.5 block text-[11px] text-slate-400">{part.name}</span>
          </button>
        ))}
      </div>
      {/* Bölüm değişince yarım kalan alıştırma kaybolmaz. */}
      {EXAM_PARTS.filter((part) => opened[part.id]).map((part) => (
        <div key={part.id} className={active === part.id ? '' : 'hidden'}>
          <PartPractice part={part} lang={lang} aiPayload={aiPayload} ensureKey={ensureKey} />
        </div>
      ))}
    </div>
  );
}
