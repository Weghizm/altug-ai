import React, { useState, useEffect, useRef } from 'react';
import { apiFetch, errorDetail, saveRecordsOnDevice } from '../api';
import { useDraft } from '../useDraft';
import { LANGUAGES } from '../i18nRuntime';
import { PROVIDERS, useAiSettings } from '../aiSettings';
import AiSettingsPanel from './AiSettingsPanel';
import AnamnesisSolver from './AnamnesisSolver';
import FspHub from './FspHub';
import ExamPhrases from './ExamPhrases';
import StartGuide, { isGuideClosed, rememberGuideClosed } from './StartGuide';
import KpOverview from './KpOverview';
import AtaExamInfo from './AtaExamInfo';
import { readPlan, storePlan } from '../bescheidPlan';
import {
  CheckCircle2, XCircle, Clock, Stethoscope,
  Activity, ShieldAlert, Sparkles, ChevronRight, RotateCcw,
  Trash2, Eye, EyeOff, BookOpen, AlertTriangle, ClipboardCheck,
  CircleHelp, Info, Languages, LayoutGrid, MessagesSquare, Settings2
} from 'lucide-react';

function SafetyAlerts({ items, isDe }) {
  if (!items?.length) return null;
  return (
    <div className="mt-3 rounded-xl bg-red-950/60 border border-red-500/40 p-3 space-y-1">
      <div className="text-xs font-bold text-red-300 flex items-center space-x-1.5">
        <ShieldAlert className="w-4 h-4" />
        <span>{isDe ? 'Patientensicherheits-Hinweise:' : 'Hasta Güvenliği Uyarıları:'}</span>
      </div>
      {items.map((a, i) => <div key={i} className="text-xs text-red-200">• {a}</div>)}
    </div>
  );
}

const OVERVIEW_KEY = 'sinav_genel_bakis';

// Sunucu uyanırken Genel Bakış boş kalmasın diye son bilgiler bu cihazda durur (yalnızca misafirde).
function savedOverview(user) {
  if (user?.role !== 'guest') return null;
  try { return JSON.parse(localStorage.getItem(OVERVIEW_KEY)); } catch { return null; }
}

export default function KenntnispruefungHub({ lang = 'tr', documents = [], selectedDocId, currentUser, providerKeys, onSettingsChanged, onOpenLibrary }) {
  const isDe = lang === 'de';

  const [subMode, setSubMode] = useDraft('kp:subMode', 'overview'); // 'overview' | 'oral' | 'practical' | 'fsp' | 'anamnesis'
  const [lastOverview] = useState(() => savedOverview(currentUser));
  const [curriculum, setCurriculum] = useState(lastOverview?.curriculum || null);
  const [progress, setProgress] = useState(lastOverview?.progress || null);
  const [attempts, setAttempts] = useState(lastOverview?.attempts || []);
  const [loadingInit, setLoadingInit] = useState(!lastOverview?.curriculum);

  // Shared generation options
  const [examLang, setExamLang] = useDraft('kp:examLang', lang);
  const [docIds, setDocIds] = useState(selectedDocId ? [selectedDocId] : []);

  const [plan, setPlan] = useState(readPlan);

  // Oral exam states
  const [focusKb, setFocusKb] = useDraft('kp:focusKb', 'ALL');
  const [oralTopic, setOralTopic] = useDraft('kp:oralTopic', '');
  const [oralCase, setOralCase] = useDraft('kp:oralCase', null);
  const [oralStep, setOralStep] = useDraft('kp:oralStep', 'prep'); // 'prep' | 'exam' | 'result'
  const [oralSummary, setOralSummary] = useDraft('kp:oralSummary', '');
  const [oralAnswers, setOralAnswers] = useDraft('kp:oralAnswers', {});
  const [oralResult, setOralResult] = useDraft('kp:oralResult', null);
  const [oralLoading, setOralLoading] = useState(false);
  const [showHints, setShowHints] = useState({});
  const [prepSeconds, setPrepSeconds] = useDraft('kp:prepSeconds', 0);

  // Practical exam states
  const [pracDomain, setPracDomain] = useDraft('kp:pracDomain', 'viszeral_gefaess');
  const [pracUrgency, setPracUrgency] = useDraft('kp:pracUrgency', 'elective');
  const [pracTopic, setPracTopic] = useDraft('kp:pracTopic', '');
  const [pracScenario, setPracScenario] = useDraft('kp:pracScenario', null);
  const [activePhaseIdx, setActivePhaseIdx] = useDraft('kp:activePhaseIdx', 0);
  const [pracActions, setPracActions] = useDraft('kp:pracActions', {});
  const [pracResult, setPracResult] = useDraft('kp:pracResult', null);
  const [pracLoading, setPracLoading] = useState(false);
  const [showModelInResult, setShowModelInResult] = useState(true);
  const [translating, setTranslating] = useState(false);

  const ai = useAiSettings({ user: currentUser, providerKeys, onSettingsChanged });
  const [showAiPanel, setShowAiPanel] = useState(false);
  const [showGuide, setShowGuide] = useState(() => !isGuideClosed());
  const [editingPlan, setEditingPlan] = useState(false);
  const [overviewTab, setOverviewTab] = useDraft('kp:genelSekme', 'plan'); // 'plan' | 'info'
  const [opened, setOpened] = useState({ [subMode]: true });
  const isExamSection = ['overview', 'oral', 'practical'].includes(subMode);

  const sections = [
    { id: 'overview', icon: LayoutGrid, label: isDe ? 'Übersicht' : 'Genel Bakış', short: isDe ? 'Start' : 'Genel' },
    { id: 'oral', icon: MessagesSquare, label: isDe ? 'Mündliche Prüfung' : 'Sözlü Sınav', short: isDe ? 'Mündlich' : 'Sözlü' },
    { id: 'practical', icon: Activity, label: isDe ? 'Praktische Prüfung' : 'Pratik Sınav', short: isDe ? 'Praktisch' : 'Pratik' },
    { id: 'fsp', icon: Languages, label: isDe ? 'FSP Sprachprüfung' : 'FSP Dil Sınavı', short: 'FSP' },
    { id: 'anamnesis', icon: Stethoscope, label: isDe ? 'Anamnese lösen' : 'Anamnez Çöz', short: isDe ? 'Anamnese' : 'Anamnez' },
  ];

  const openSection = (id) => {
    setSubMode(id);
    setErrorMsg('');
    setOpened((prev) => ({ ...prev, [id]: true }));
  };

  const scrollToId = (id) =>
    setTimeout(() => document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 50);

  const closeGuide = () => {
    rememberGuideClosed();
    setShowGuide(false);
  };

  const openExamInfo = () => {
    openSection('overview');
    setOverviewTab('info');
    scrollToId('overview-tabs');
  };

  const openGuide = () => {
    openSection('overview');
    setOverviewTab('plan');
    setShowGuide(true);
    scrollToId('start-guide');
  };

  // Anahtar yoksa isteği göndermeden ayar panelini açar.
  const ensureKey = () => {
    if (!ai.isMissing) return true;
    setShowAiPanel(true);
    window.scrollTo({ top: 0, behavior: 'smooth' });
    return false;
  };

  const [errorMsg, setErrorMsg] = useState('');

  // Hata kutusu sayfanın üstünde; altta düğmeye basan da görsün.
  const showError = (message) => {
    setErrorMsg(message);
    scrollToId('exam-error');
  };

  const safeJson = async (res) => {
    const text = await res.text();
    try {
      return JSON.parse(text);
    } catch {
      throw new Error(`Sunucu yanıtı (${res.status}): ${text.slice(0, 120)}`);
    }
  };

  // Bir vakanın hazır çevirileri: dil değiştirince yeniden istek gitmez, geri dönünce özgün metin gelir.
  const versions = useRef(new WeakMap());

  // Çevrilmiş vakayı, çevrilemezse null döner.
  const translateItem = async (kind, item, newLang) => {
    const known = versions.current.get(item) || { source: item, [item.language]: item };
    if (!known[newLang]) {
      const res = await apiFetch(`/api/kp/${kind}/translate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ data: known.source, target_language: newLang, ...ai.payload }),
      });
      const d = await safeJson(res);
      const result = d.case || d.scenario;
      if (!res.ok || !result || result.ai_error) {
        setErrorMsg(result?.ai_error ? `AI Çeviri Uyarısı: ${result.ai_error}` : errorDetail(d, 'Çeviri yapılamadı.'));
        return null;
      }
      known[newLang] = result;
    }
    versions.current.set(item, known);
    versions.current.set(known[newLang], known);
    return known[newLang];
  };

  const siteLang = useRef(lang);
  const handleExamLangChange = async (newLang) => {
    const previous = examLang;
    setExamLang(newLang);
    const jobs = [['oral', oralCase, setOralCase], ['practical', pracScenario, setPracScenario]]
      .filter(([, item]) => item && item.language !== newLang);
    if (!jobs.length) return;
    const ready = jobs.every(([, item]) => versions.current.get(item)?.[newLang]);
    if (!ready && !ensureKey()) {
      setExamLang(previous);
      return;
    }

    setTranslating(true);
    setErrorMsg('');
    try {
      for (const [kind, item, setItem] of jobs) {
        const result = await translateItem(kind, item, newLang);
        if (result) setItem((now) => (now === item ? result : now));
        // Menü eski dile döner; aynı dil seçilerek yeniden denenebilir.
        else setExamLang(item.language || previous);
      }
    } catch (err) {
      setExamLang(previous);
      setErrorMsg('Çeviri hatası: ' + err.message);
    } finally {
      setTranslating(false);
    }
  };

  useEffect(() => {
    // Yalnızca site dili değişince; sayfa yenilenince seçili sınav dili korunur.
    if (siteLang.current === lang) return;
    siteLang.current = lang;
    if (lang !== examLang) handleExamLangChange(lang);
  }, [lang]);

  useEffect(() => {
    if (selectedDocId) {
      setDocIds([selectedDocId]);
    }
  }, [selectedDocId]);

  const fetchCurriculum = async () => {
    try {
      const res = await apiFetch('/api/kp/curriculum');
      const data = await safeJson(res);
      if (data.success) {
        setCurriculum(data.curriculum);
        setProgress(data.progress);
        setAttempts(data.attempts || []);
        if (currentUser?.role === 'guest') {
          const { curriculum: plan, progress: done, attempts: tries } = data;
          try { localStorage.setItem(OVERVIEW_KEY, JSON.stringify({ curriculum: plan, progress: done, attempts: tries })); } catch { /* depo dolu: yalnızca hızlı açılış olmaz */ }
        }
        saveRecordsOnDevice();
      }
    } catch (err) {
      console.error('KP müfredatı yüklenemedi:', err);
    } finally {
      setLoadingInit(false);
    }
  };

  useEffect(() => {
    fetchCurriculum();
  }, [currentUser?.id]);

  // Prep timer when in oral 'prep' step
  useEffect(() => {
    if (subMode !== 'oral' || !oralCase || oralStep !== 'prep') return;
    const timer = setInterval(() => setPrepSeconds((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [subMode, oralCase, oralStep]);

  const formatTimer = (secs) => {
    const m = String(Math.floor(secs / 60)).padStart(2, '0');
    const s = String(secs % 60).padStart(2, '0');
    return `${m}:${s}`;
  };

  // ---------------- ORAL HANDLERS ----------------
  const handleGenerateOral = async (kbOverride = null) => {
    if (!ensureKey()) return;
    const targetKb = kbOverride || focusKb;
    if (kbOverride) setFocusKb(kbOverride);
    setSubMode('oral');
    setOralLoading(true);
    setErrorMsg('');
    try {
      const res = await apiFetch('/api/kp/oral/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          focus_kb: targetKb,
          areas: plan?.areas,
          custom_topic: oralTopic,
          doc_ids: docIds,
          language: examLang,
          ...ai.payload,
        }),
      });
      const data = await safeJson(res);
      if (data.success && data.case) {
        // Eski vaka ve yanıtlar ancak yenisi gelince silinir.
        setOralResult(null);
        setOralSummary('');
        setOralAnswers({});
        setShowHints({});
        setPrepSeconds(0);
        setOralCase(data.case);
        setExamLang(data.case.language || examLang);
        setOralStep('prep');
        if (data.case.ai_error) {
          setErrorMsg(`Gemini API Hatası (Demo moda geçildi): ${data.case.ai_error}`);
        }
      } else {
        showError(errorDetail(data, 'Sözlü vaka oluşturulamadı.'));
      }
    } catch (err) {
      showError('Sunucu hatası: ' + err.message);
    } finally {
      setOralLoading(false);
    }
  };

  const handleEvaluateOral = async () => {
    if (!oralCase || !ensureKey()) return;
    if (!Object.values(oralAnswers).some((a) => a.trim())) {
      showError('Önce en az bir soruya yanıt yazın.');
      return;
    }
    setOralLoading(true);
    setErrorMsg('');
    try {
      const res = await apiFetch('/api/kp/oral/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          case_data: oralCase,
          user_answers: oralAnswers,
          user_summary: oralSummary,
          language: examLang,
          ...ai.payload,
        }),
      });
      const data = await safeJson(res);
      if (data.success && data.evaluation) {
        setOralResult(data.evaluation);
        setOralStep('result');
        fetchCurriculum();
      } else {
        showError(errorDetail(data, 'Değerlendirme yapılamadı.'));
      }
    } catch (err) {
      showError('Sunucu hatası: ' + err.message);
    } finally {
      setOralLoading(false);
    }
  };

  // ---------------- PRACTICAL HANDLERS ----------------
  const handleGeneratePractical = async (domainOverride = null) => {
    if (!ensureKey()) return;
    const targetDomain = domainOverride || pracDomain;
    if (domainOverride) setPracDomain(domainOverride);
    setSubMode('practical');
    setPracLoading(true);
    setErrorMsg('');
    try {
      const res = await apiFetch('/api/kp/practical/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          domain_id: targetDomain,
          urgency: pracUrgency,
          custom_topic: pracTopic,
          doc_ids: docIds,
          language: examLang,
          ...ai.payload,
        }),
      });
      const data = await safeJson(res);
      if (data.success && data.scenario) {
        setPracResult(null);
        setPracActions({});
        setActivePhaseIdx(0);
        setPracScenario(data.scenario);
        setExamLang(data.scenario.language || examLang);
        if (data.scenario.ai_error) {
          setErrorMsg(`Gemini API Hatası (Demo moda geçildi): ${data.scenario.ai_error}`);
        }
      } else {
        showError(errorDetail(data, 'Pratik senaryo oluşturulamadı.'));
      }
    } catch (err) {
      showError('Sunucu hatası: ' + err.message);
    } finally {
      setPracLoading(false);
    }
  };

  const handleEvaluatePractical = async () => {
    if (!pracScenario || !ensureKey()) return;
    if (!Object.values(pracActions).some((a) => a.trim())) {
      showError('Önce en az bir aşamaya yanıt yazın.');
      return;
    }
    setPracLoading(true);
    setErrorMsg('');
    try {
      const res = await apiFetch('/api/kp/practical/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          scenario_data: pracScenario,
          user_actions: pracActions,
          language: examLang,
          ...ai.payload,
        }),
      });
      const data = await safeJson(res);
      if (data.success && data.evaluation) {
        setPracResult(data.evaluation);
        fetchCurriculum();
      } else {
        showError(errorDetail(data, 'Pratik değerlendirme yapılamadı.'));
      }
    } catch (err) {
      showError('Sunucu hatası: ' + err.message);
    } finally {
      setPracLoading(false);
    }
  };

  const handleDeleteAttempt = async (id) => {
    try {
      await apiFetch(`/api/kp/attempts/${id}`, { method: 'DELETE' });
      fetchCurriculum();
    } catch (err) {
      console.error(err);
    }
  };

  // Kullanıcının Bescheid'ı girilmişse onun alanları ve saatleri, yoksa varsayılan plan geçerli.
  const kbs = plan?.areas.length
    ? plan.areas.flatMap(({ id, hours }) => {
        const kb = curriculum?.all_kompetenzbereiche?.find((k) => k.id === id);
        return kb ? [{ ...kb, hours }] : [];
      })
    : curriculum?.oral_kompetenzbereiche || [];
  const domains = curriculum?.practical_domains || [];

  const savePlan = (next) => {
    storePlan(next);
    setPlan(next);
    setFocusKb('ALL');
  };

  return (
    <div className="space-y-6 pb-16">
      {/* BAŞLIK VE BÖLÜM MENÜSÜ */}
      <div className="no-print rounded-2xl bg-slate-900/80 border border-slate-800 shadow-lg shadow-black/20">
        <div className="p-4 sm:p-5 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-white">
              {subMode === 'fsp'
                ? (isDe ? 'FSP für ATA' : 'FSP: ATA Dil Sınavı')
                : (isDe ? 'ATA Kenntnisprüfung' : 'ATA Denklik Sınavı')}
            </h1>
            <p className="text-xs text-slate-400 mt-0.5">
              {subMode === 'fsp'
                ? (isDe ? 'Fachsprachenprüfung • Regeln der 16 Bundesländer' : 'Fachsprachenprüfung • 16 eyaletin kuralları')
                : (isDe ? 'RP Stuttgart • ATA-OTA-APrV §§ 66, 68–69' : 'Kenntnisprüfung • RP Stuttgart • ATA-OTA-APrV §§ 66, 68–69')}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {isExamSection && (
              <>
            {documents.length > 0 && (
                  <details className="relative">
                    <summary className="cursor-pointer rounded-xl border border-slate-700 px-3 py-2 text-xs">
                      {isDe ? 'Lehrbücher' : 'Kitaplar'} ({docIds.length})
                    </summary>
                    <div className="absolute end-0 z-20 mt-2 max-h-72 w-72 overflow-auto rounded-xl border border-slate-700 bg-slate-950 p-3">
                      <p className="mb-2 text-xs text-slate-400">{isDe ? 'Bis zu 5 Quellen wählen' : 'En fazla 5 kaynak seçin'}</p>
                      {documents.map(d => (
                        <label key={d.id} className="flex items-start gap-2 py-1 text-xs">
                          <input type="checkbox" checked={docIds.includes(d.id)}
                            disabled={!docIds.includes(d.id) && docIds.length >= 5}
                            onChange={() => setDocIds(ids => ids.includes(d.id) ? ids.filter(id => id !== d.id) : [...ids, d.id])} />
                          <span>{d.filename}</span>
                        </label>
                      ))}
                      <button type="button" className="mt-2 text-xs text-teal-300" onClick={() => setDocIds([])}>
                        {isDe ? 'Auswahl löschen' : 'Seçimi temizle'}
                      </button>
                    </div>
                  </details>
                )}
                <select
                  value={examLang}
                  disabled={translating}
                  aria-label={isDe ? 'Prüfungssprache' : 'Sınav dili'}
                  onChange={(e) => handleExamLangChange(e.target.value)}
                  className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-200 font-semibold disabled:opacity-50"
                >
                  {LANGUAGES.map((l) => <option key={l.id} value={l.id} lang={l.id} translate="no">{l.name}</option>)}
                </select>
              </>
            )}
            <button
              type="button"
              onClick={() => setShowAiPanel(!showAiPanel)}
              aria-expanded={showAiPanel}
              className="inline-flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-semibold border border-slate-700 bg-slate-950 hover:border-slate-500 text-slate-200"
            >
              <span className={`w-2 h-2 rounded-full ${ai.isMissing ? 'bg-amber-400' : 'bg-emerald-400'}`} />
              {PROVIDERS[ai.provider].name}
              <Settings2 className="w-3.5 h-3.5 text-slate-400" />
            </button>
            <button type="button" onClick={openGuide} title={isDe ? 'Anleitung' : 'Nasıl kullanılır?'} aria-label={isDe ? 'Anleitung' : 'Nasıl kullanılır?'}
              className="p-2 rounded-xl border border-slate-700 bg-slate-950 hover:border-slate-500 text-slate-300">
              <CircleHelp className="w-4 h-4" />
            </button>
            {translating && (
              <span className="text-[11px] font-bold text-teal-300 animate-pulse">
                {examLang === 'de' ? 'Wird übersetzt...' : 'Çevriliyor...'}
              </span>
            )}
          </div>
        </div>

        <nav aria-label={isDe ? 'Prüfungsbereiche' : 'Sınav bölümleri'} className="grid grid-cols-5 gap-1 p-1.5 border-t border-slate-800">
          {sections.map(({ id, icon: Icon, label, short }) => (
            <button
              key={id}
              type="button"
              onClick={() => openSection(id)}
              aria-current={subMode === id ? 'page' : undefined}
              className={`min-w-0 flex flex-col sm:flex-row items-center justify-center gap-1 sm:gap-2 px-1 sm:px-3 py-2.5 rounded-xl font-semibold transition-colors ${
                subMode === id ? 'bg-teal-600 text-white' : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800'
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="lg:hidden text-[11px] sm:text-xs">{short}</span>
              <span className="hidden lg:inline text-xs">{label}</span>
            </button>
          ))}
        </nav>
      </div>

      {showGuide && subMode === 'overview' && overviewTab === 'plan' && !loadingInit && (
        <div id="start-guide" className="scroll-mt-20">
          <StartGuide
            isDe={isDe}
            done={{ key: ai.isSaved, bescheid: Boolean(plan), books: documents.length > 0, exam: attempts.length > 0 }}
            onKey={() => { setShowAiPanel(true); scrollToId('ai-settings'); }}
            onBescheid={() => { setEditingPlan(true); scrollToId('exam-plan'); }}
            onBooks={onOpenLibrary}
            onStart={() => openSection('oral')}
            onClose={closeGuide}
          />
        </div>
      )}

      {showAiPanel && (
        <div id="ai-settings" className="scroll-mt-20">
          <AiSettingsPanel ai={ai} lang={lang} onSave={() => setShowAiPanel(true)} onClose={() => setShowAiPanel(false)} />
        </div>
      )}

      {ai.isMissing && !showAiPanel && subMode !== 'fsp' && !(subMode === 'overview' && (showGuide || overviewTab === 'info')) && (
        <div className="no-print rounded-2xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs text-amber-200">
          <span>
            {isDe
              ? `Für ${PROVIDERS[ai.provider].name} ist noch kein API-Schlüssel gespeichert.`
              : `${PROVIDERS[ai.provider].name} için henüz API anahtarı eklenmedi.`}
          </span>
          <button type="button" onClick={() => setShowAiPanel(true)}
            className="px-3 py-1.5 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 font-bold">
            {isDe ? 'So geht’s' : 'Nasıl alınır?'}
          </button>
        </div>
      )}

      {/* Açılan bölüm gizlense de bağlı kalır; yarım kalan sınav kaybolmaz. */}
      {opened.fsp && (
        <div className={subMode === 'fsp' ? '' : 'hidden'}>
          <FspHub lang={lang} aiPayload={ai.payload} ensureKey={ensureKey} />
        </div>
      )}
      {opened.anamnesis && (
        <div className={subMode === 'anamnesis' ? '' : 'hidden'}>
          <AnamnesisSolver lang={lang} selectedDocId={selectedDocId} aiPayload={ai.payload} ensureKey={ensureKey} />
        </div>
      )}

      {errorMsg && (
        <div id="exam-error" role="alert" className="scroll-mt-24 rounded-xl bg-red-950/60 border border-red-500/40 p-3.5 text-xs text-red-200 flex items-center space-x-2">
          <AlertTriangle className="w-4 h-4 text-red-400 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* ==================== 1. GENEL BAKIŞ ==================== */}
      {subMode === 'overview' && (
        <nav id="overview-tabs" aria-label={isDe ? 'Übersicht' : 'Genel Bakış'} className="no-print scroll-mt-20 flex gap-5 border-b border-slate-800 px-1">
          {[
            { id: 'plan', icon: LayoutGrid, label: isDe ? 'Mein Prüfungsplan' : 'Sınav planım' },
            { id: 'info', icon: Info, label: isDe ? 'Prüfungsinfo' : 'Sınav Bilgisi' },
          ].map(({ id, icon: Icon, label }) => (
            <button key={id} type="button" onClick={() => setOverviewTab(id)} aria-current={overviewTab === id ? 'page' : undefined}
              className={`-mb-px inline-flex items-center gap-1.5 border-b-2 py-2.5 text-xs font-semibold transition-colors ${
                overviewTab === id ? 'border-teal-400 text-teal-300' : 'border-transparent text-slate-400 hover:text-slate-100'
              }`}>
              <Icon className="w-3.5 h-3.5 shrink-0" />{label}
            </button>
          ))}
        </nav>
      )}
      {(subMode === 'oral' || subMode === 'practical') && (
        <button type="button" onClick={openExamInfo} className="no-print inline-flex items-center gap-1.5 px-1 text-xs font-semibold text-teal-300 hover:underline">
          <Info className="w-3.5 h-3.5 shrink-0" />{isDe ? 'Wie läuft diese Prüfung ab?' : 'Bu sınav nasıl işliyor?'}
        </button>
      )}
      {subMode === 'overview' && overviewTab === 'info' && <AtaExamInfo isDe={isDe} onPractice={openSection} />}
      {subMode === 'overview' && overviewTab === 'plan' && (
        loadingInit ? (
          <div className="text-center py-12 text-xs text-slate-400">
            {isDe ? 'Daten werden geladen...' : 'Denklik bildirimi verileri yükleniyor...'}
          </div>
        ) : (
          <KpOverview
            isDe={isDe}
            kbs={kbs}
            allKbs={curriculum?.all_kompetenzbereiche || kbs}
            domains={domains}
            progress={progress}
            attempts={attempts}
            plan={plan}
            onSavePlan={savePlan}
            editing={editingPlan}
            setEditing={setEditingPlan}
            aiPayload={ai.payload}
            ensureKey={ensureKey}
            onOral={handleGenerateOral}
            onPractical={handleGeneratePractical}
            onDeleteAttempt={handleDeleteAttempt}
          />
        )
      )}

      {/* ==================== 2. MÜNDLICHE PRÜFUNG ==================== */}
      {subMode === 'oral' && (
        <div className="space-y-5">
          {/* Üst Kontrol */}
          <div className="rounded-2xl bg-slate-900/90 border border-slate-800 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-bold text-slate-300">
                  {isDe ? 'Schwerpunkt:' : 'Odak Alanı:'}
                </span>
                <select
                  value={focusKb}
                  onChange={(e) => setFocusKb(e.target.value)}
                  className="max-w-full min-w-0 bg-slate-950 border border-slate-700 rounded-xl px-3 py-1.5 text-xs text-slate-100"
                >
                  <option value="ALL">{isDe ? 'Alle Bereiche' : 'Tüm alanlar'}</option>
                  {kbs.map((kb) => (
                    <option key={kb.id} value={kb.id}>
                      {kb.id} ({kb.hours}h)
                    </option>
                  ))}
                </select>
              </div>

              <button
                onClick={() => handleGenerateOral()}
                disabled={oralLoading}
                className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white text-xs font-bold flex items-center space-x-2"
              >
                <Sparkles className="w-4 h-4" />
                <span>
                  {oralLoading
                    ? (isDe ? 'Fallbeispiel wird erstellt...' : 'Vaka Hazırlanıyor...')
                    : oralTopic.trim()
                      ? (isDe ? 'Gewählten Fall generieren' : 'Seçili Vakayı Üret')
                      : (isDe ? 'Zufälliges Fallbeispiel' : 'Rastgele Vaka Üret')}
                </span>
              </button>
            </div>

            <div className="flex flex-col sm:flex-row gap-2 items-stretch sm:items-center">
              <input
                type="text"
                value={oralTopic}
                onChange={(e) => setOralTopic(e.target.value)}
                placeholder={
                  isDe
                    ? 'Optional: Eigenes Fallthema eingeben (leer = zufälliger Fall, z.B. Sectio, Knie-TEP, Cholezystektomie)...'
                    : 'İsteğe bağlı: Vaka konusu yazın (boş bırakırsanız rastgele gelir, örn: Sectio, Knie-TEP, Cholezystektomie)...'
                }
                className="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-teal-500"
              />
              {oralTopic && (
                <button
                  onClick={() => setOralTopic('')}
                  className="px-2.5 py-1.5 rounded-xl bg-slate-800 text-[11px] text-slate-300 hover:text-white"
                >
                  {isDe ? 'Zufällig' : 'Rastgele'}
                </button>
              )}
            </div>

            <div className="flex flex-wrap gap-1.5">
              {['Knie-TEP (RSI)', 'Lap. Cholezystektomie', 'Notsectio (Präeklampsie)', 'Ambulante Hernie (LMA)', 'Carotis-TEA / Gefäß', 'HNO Laser-OP'].map((chip) => (
                <button
                  key={chip}
                  onClick={() => setOralTopic(chip)}
                  className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition-colors ${
                    oralTopic === chip
                      ? 'bg-teal-500/20 border-teal-500/50 text-teal-300'
                      : 'bg-slate-950/70 border-slate-800 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {chip}
                </button>
              ))}
            </div>
          </div>

          <ExamPhrases exam="oral" step={oralCase ? oralStep : 'prep'} lang={lang} />

          {!oralCase && !oralLoading && (
            <div className="rounded-2xl bg-slate-900/60 border border-dashed border-slate-700 p-10 text-center space-y-2">
              <BookOpen className="w-8 h-8 text-teal-400 mx-auto" />
              <div className="text-sm font-bold text-slate-200">
                {isDe
                  ? 'Mündliche Prüfung: Vorbereitungszeit → Fallbesprechung'
                  : 'Sözlü Sınav: Vaka Hazırlığı → Komisyon Görüşmesi'}
              </div>
              <p className="text-xs text-slate-400 max-w-lg mx-auto">
                {isDe
                  ? `Klicken Sie oben auf den Button, um ein Prüfungsgespräch über ${kbs.map((kb) => kb.id).join(', ')} zu starten.`
                  : `Komisyon görüşmesini başlatmak için yukarıdaki butona tıklayın. Sorulacak alanlar: ${kbs.map((kb) => kb.id).join(', ')}`}
              </p>
            </div>
          )}

          {oralCase && (
            <div className="space-y-5">
              {/* Vaka Kartı */}
              <div className="rounded-2xl bg-slate-900/90 border border-teal-500/30 p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-bold text-teal-400 uppercase">{oralCase.setting}</span>
                    <h3 className="text-lg font-black text-slate-100">{oralCase.title}</h3>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`px-2.5 py-1 rounded-lg text-[11px] font-bold border ${
                      oralCase.is_mock
                        ? 'bg-amber-500/15 border-amber-500/30 text-amber-300'
                        : 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300'
                    }`}>
                      {oralCase.is_mock
                        ? (isDe ? '📋 Demo-Modus (API-Key in Einstellungen)' : '📋 Demo Modu (Ayarlar’dan API Key Girin)')
                        : `⚡ ${(oralCase.provider || ai.provider).toUpperCase()}`}
                    </span>
                    {oralStep === 'prep' && (
                      <div className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-xl bg-amber-500/15 border border-amber-500/30 text-amber-300 text-xs font-bold">
                        <Clock className="w-3.5 h-3.5" />
                        <span>{isDe ? 'Vorbereitungszeit' : 'Hazırlık Süresi'}: {formatTimer(prepSeconds)}</span>
                      </div>
                    )}
                  </div>
                </div>

                <p className="text-xs sm:text-sm text-slate-200 leading-relaxed bg-slate-950/70 border border-slate-800 rounded-xl p-3.5 whitespace-pre-line">
                  {oralCase.patient_vignette}
                </p>

                <div className="text-xs text-teal-300 bg-teal-950/30 border border-teal-500/20 rounded-xl px-3.5 py-2 font-mono">
                  {oralCase.vitals_and_labs}
                </div>
              </div>

              {/* AŞAMA 1: HAZIRLIK */}
              {oralStep === 'prep' && (
                <div className="rounded-2xl bg-slate-900/90 border border-slate-800 p-5 space-y-4">
                  <h4 className="text-sm font-bold text-amber-300 flex items-center space-x-2">
                    <ClipboardCheck className="w-4 h-4" />
                    <span>
                      {isDe
                        ? 'Vorbereitungszeit: Strukturieren Sie Ihre Gedanken'
                        : 'Vaka Hazırlık Rehberi (Komisyon Öncesi)'}
                    </span>
                  </h4>
                  <ul className="space-y-2">
                    {(oralCase.prep_checklist || []).map((item, idx) => (
                      <li key={idx} className="text-xs text-slate-300 flex items-start space-x-2">
                        <ChevronRight className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>

                  {/* SINAV BAŞLANGICI: YAZILI/SÖZLÜ VAKA ÖZETİ (FALLVORSTELLUNG) */}
                  <div className="pt-2 border-t border-slate-800 space-y-2">
                    <div className="flex items-center justify-between">
                      <label className="text-xs font-bold text-teal-300">
                        {isDe
                          ? '1. Schritt in der Prüfung: Ihre einleitende Fallvorstellung / Fallzusammenfassung'
                          : 'Sınavın İlk Adımı: Komisyona Vaka Özeti (Fallvorstellung)'}
                      </label>
                      <span className="text-[11px] text-slate-400">
                        {isDe ? 'Patient • Risiken • Sicherheit • Team • Hygiene' : 'Hasta • Risk • Güvenlik • Ekip • Hijyen'}
                      </span>
                    </div>
                    <textarea
                      rows={4}
                      value={oralSummary}
                      onChange={(e) => setOralSummary(e.target.value)}
                      placeholder={
                        isDe
                          ? 'Fassen Sie den Fall für die Kommission kurz und strukturiert zusammen (Patient & OP, Anästhesie-/Aspirationsrisiko, Sicherheitsvorfall, Teamkonflikt, Hygieneproblem)...'
                          : 'Vakayı komisyona sunacağınız gibi yapılandırılmış özetleyin (Hasta & OP, anestezi riski, güvenlik olayı, ekip çatışması, hijyen sorunu)...'
                      }
                      className="w-full bg-slate-950 border border-slate-700 rounded-xl p-3 text-xs text-slate-100 focus:outline-none focus:border-teal-500"
                    />
                  </div>

                  <button
                    onClick={() => setOralStep('exam')}
                    className="w-full py-3 rounded-xl bg-teal-600 hover:bg-teal-500 text-white text-xs font-black"
                  >
                    {isDe
                      ? 'Fallvorstellung abschließen & Leitfragen starten →'
                      : 'Özeti Tamamla ve Komisyon Sorularına Geç →'}
                  </button>
                </div>
              )}

              {/* AŞAMA 2: 5 KOMİSYON SORUSU */}
              {oralStep === 'exam' && (
                <div className="space-y-4">
                  {(oralCase.questions || []).map((q, idx) => {
                    const qKey = q.id || `${q.kb_id}_${idx}`;
                    return (
                    <div key={qKey} className="rounded-2xl bg-slate-900/90 border border-slate-800 p-4 space-y-3">
                      <div className="flex items-center justify-between gap-2">
                        <span className="px-2.5 py-1 rounded-lg bg-teal-500/15 text-teal-300 text-[11px] font-bold">
                          {idx + 1}. {q.kb_label}
                        </span>
                        <button
                          onClick={() => setShowHints((p) => ({ ...p, [qKey]: !p[qKey] }))}
                          className="text-[11px] text-slate-400 hover:text-amber-300 flex items-center space-x-1"
                        >
                          {showHints[qKey] ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                          <span>{isDe ? 'Stichworte' : 'İpuçları'}</span>
                        </button>
                      </div>

                      <div className="text-sm font-semibold text-slate-100">{q.question}</div>

                      {showHints[qKey] && q.hints && (
                        <div className="text-[11px] text-amber-300 bg-amber-950/30 border border-amber-500/20 rounded-lg px-3 py-1.5">
                          💡 {q.hints.join(' • ')}
                        </div>
                      )}

                      <textarea
                        rows={4}
                        value={oralAnswers[qKey] || ''}
                        onChange={(e) => setOralAnswers((p) => ({ ...p, [qKey]: e.target.value }))}
                        placeholder={
                          isDe
                            ? 'Ihre Antwort für die Prüfungskommission...'
                            : 'Komisyona vereceğiniz yanıtı buraya yazın...'
                        }
                        className="w-full bg-slate-950 border border-slate-700 rounded-xl p-3 text-xs text-slate-100 focus:outline-none focus:border-teal-500"
                      />
                    </div>
                    );
                  })}

                  <button
                    onClick={handleEvaluateOral}
                    disabled={oralLoading}
                    className="w-full py-3.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-sm font-black shadow-lg"
                  >
                    {oralLoading
                      ? (isDe ? 'Kommission bewertet...' : 'Komisyon Değerlendiriyor...')
                      : (isDe ? 'Antworten zur Bewertung einreichen' : 'Yanıtları Komisyona Sun ve Puanla')}
                  </button>
                </div>
              )}

              {/* AŞAMA 3: SONUÇ */}
              {oralStep === 'result' && oralResult && (
                <div className="space-y-4">
                  <div
                    className={`rounded-2xl border p-5 ${
                      oralResult.passed
                        ? 'bg-emerald-950/30 border-emerald-500/40'
                        : 'bg-red-950/30 border-red-500/40'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="flex items-center space-x-3">
                        {oralResult.passed ? (
                          <CheckCircle2 className="w-8 h-8 text-emerald-400" />
                        ) : (
                          <XCircle className="w-8 h-8 text-red-400" />
                        )}
                        <div>
                          <div className="text-lg font-black text-slate-100">
                            {isDe ? 'Note' : 'Alman Notu'}: {oralResult.overall_grade} ({oralResult.grade_label})
                          </div>
                          <div className={`text-xs font-bold ${oralResult.passed ? 'text-emerald-300' : 'text-red-300'}`}>
                            {oralResult.passed
                              ? (isDe ? 'BESTANDEN (≤ 4,0)' : 'GEÇTİ (≤ 4,0)')
                              : (isDe ? 'NICHT BESTANDEN (> 4,0)' : 'KALDI (> 4,0)')}
                          </div>
                        </div>
                      </div>

                      <button
                        onClick={() => handleGenerateOral()}
                        disabled={oralLoading}
                        className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-xs font-bold text-slate-200 flex items-center space-x-1.5"
                      >
                        <RotateCcw className="w-3.5 h-3.5" />
                        <span>{isDe ? 'Neuer Fall' : 'Yeni Vaka'}</span>
                      </button>
                    </div>

                    <SafetyAlerts items={oralResult.safety_alerts} isDe={isDe} />
                    <p className="text-xs text-slate-200 mt-3 leading-relaxed">{oralResult.overall_feedback}</p>
                  </div>

                  {/* VAKA ÖZETİ DEĞERLENDİRMESİ */}
                  {oralResult.summary_evaluation && (
                    <div className="rounded-2xl bg-slate-900/90 border border-teal-500/30 p-4 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-teal-300">
                          {isDe ? 'Bewertung: Einleitende Fallvorstellung' : 'Değerlendirme: Başlangıç Vaka Özeti (Fallvorstellung)'}
                        </span>
                        {oralResult.summary_evaluation.score_percent != null && (
                          <span className="px-2 py-0.5 rounded-md bg-teal-500/15 text-teal-300 text-xs font-bold">
                            {oralResult.summary_evaluation.score_percent}%
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-300">{oralResult.summary_evaluation.feedback}</p>
                      {oralResult.summary_evaluation.model_summary && (
                        <div className="rounded-xl bg-slate-950/80 border border-slate-800 p-3 text-xs text-teal-200 whitespace-pre-line">
                          <span className="font-bold text-teal-400">
                            {isDe ? 'Muster-Fallvorstellung: ' : 'Örnek Vaka Özeti: '}
                          </span>
                          {oralResult.summary_evaluation.model_summary}
                        </div>
                      )}
                    </div>
                  )}

                  {/* KB bazlı geri bildirim + model cevaplar */}
                  {(oralCase.questions || []).map((q, idx) => {
                    const ev = (oralResult.kb_evaluations || []).find((x) => x.id === q.id);
                    return (
                      <div key={q.id || `${q.kb_id}_${idx}`} className="rounded-2xl bg-slate-900/90 border border-slate-800 p-4 space-y-2.5">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-bold text-teal-300">{q.kb_label}</span>
                          {ev?.grade != null && (
                            <span
                              className={`px-2 py-0.5 rounded-md text-xs font-bold ${
                                ev.grade <= 4.0 ? 'bg-emerald-500/15 text-emerald-300' : 'bg-red-500/15 text-red-300'
                              }`}
                            >
                              {isDe ? 'Note' : 'Not'}: {ev.grade}{ev.score_percent != null && ` (${ev.score_percent}%)`}
                            </span>
                          )}
                        </div>
                        <div className="text-xs font-semibold text-slate-200">{q.question}</div>
                        {ev && <div className="text-xs text-slate-300">{ev.feedback}</div>}
                        <div className="rounded-xl bg-slate-950/80 border border-slate-800 p-3 text-xs text-teal-200 whitespace-pre-line">
                          <span className="font-bold text-teal-400">
                            {isDe ? 'Musterlösung: ' : 'Örnek Komisyon Cevabı: '}
                          </span>
                          {q.model_answer}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* ==================== 3. PRAKTISCHE PRÜFUNG ==================== */}
      {subMode === 'practical' && (
        <div className="space-y-5">
          {/* Üst Kontrol */}
          <div className="rounded-2xl bg-slate-900/90 border border-slate-800 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="min-w-0 max-w-full flex flex-wrap items-center gap-2">
                <select
                  value={pracDomain}
                  onChange={(e) => setPracDomain(e.target.value)}
                  className="max-w-full min-w-0 bg-slate-950 border border-slate-700 rounded-xl px-3 py-1.5 text-xs text-slate-100"
                >
                  {domains.map((d) => (
                    <option key={d.id} value={d.id}>
                      {isDe ? d.title_de : d.title_tr}
                    </option>
                  ))}
                </select>

                <select
                  value={pracUrgency}
                  onChange={(e) => setPracUrgency(e.target.value)}
                  className="max-w-full min-w-0 bg-slate-950 border border-slate-700 rounded-xl px-3 py-1.5 text-xs text-slate-100"
                >
                  <option value="elective">{isDe ? 'Elektiv (Planmäßig)' : 'Elektif (Planlı)'}</option>
                  <option value="emergency">{isDe ? 'Notfall / Eilig (RSI)' : 'Acil / İvedilikli (RSI)'}</option>
                </select>
              </div>

              <button
                onClick={() => handleGeneratePractical()}
                disabled={pracLoading}
                className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-500 disabled:opacity-50 text-white text-xs font-bold flex items-center space-x-2"
              >
                <Activity className="w-4 h-4" />
                <span>
                  {pracLoading
                    ? (isDe ? 'Situation wird geladen...' : 'Senaryo Hazırlanıyor...')
                    : (isDe ? 'Neue Behandlungssituation starten' : 'Yeni Pratik Durum Başlat')}
                </span>
              </button>
            </div>

            <input
              type="text"
              value={pracTopic}
              onChange={(e) => setPracTopic(e.target.value)}
              placeholder={
                isDe
                  ? 'Optional: Konkrete OP eingeben (leer = zufällig aus gewähltem Bereich, z.B. Hüft-TEP, TUR-P, Ileus)...'
                  : 'İsteğe bağlı: Belirli bir ameliyat yazın (boş = seçili alandan rastgele, örn: Hüft-TEP, TUR-P, Ileus)...'
              }
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-teal-500"
            />
          </div>

          <ExamPhrases exam="practical" step={pracScenario && !pracResult ? pracScenario.phases?.[activePhaseIdx]?.phase_id : 'kommentieren'} lang={lang} />

          {!pracScenario && !pracLoading && (
            <div className="rounded-2xl bg-slate-900/60 border border-dashed border-slate-700 p-10 text-center space-y-2">
              <Stethoscope className="w-8 h-8 text-teal-400 mx-auto" />
              <div className="text-sm font-bold text-slate-200">
                {isDe
                  ? 'Praktische Prüfung: 4 Phasen am Patienten (max. 120 Min.)'
                  : 'Pratik Sınav: Hasta Başında 4 Aşama (maks. 120 dk)'}
              </div>
              <p className="text-xs text-slate-400 max-w-lg mx-auto">
                {isDe
                  ? 'Wählen Sie einen der 4 Fachbereiche nach RP Stuttgart Vorgabe und durchlaufen Sie Vorbereitung, Einleitung, Aufrechterhaltung/Komplikation und Ausleitung.'
                  : 'RP Stuttgart yönergesindeki 4 cerrahi alandan birini seçin; hazırlık, indüksiyon, idame/komplikasyon ve uyandırma/teslim adımlarını uygulayın.'}
              </p>
            </div>
          )}

          {pracScenario && !pracResult && (
            <div className="space-y-4">
              {/* Hasta Özeti */}
              <div className="rounded-2xl bg-slate-900/90 border border-teal-500/30 p-5 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-bold text-teal-400 uppercase">
                      {pracScenario.domain_title}
                    </span>
                    <h3 className="text-lg font-black text-slate-100">{pracScenario.op_title}</h3>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className={`px-2.5 py-1 rounded-lg text-[11px] font-bold border ${
                      pracScenario.is_mock
                        ? 'bg-amber-500/15 border-amber-500/30 text-amber-300'
                        : 'bg-emerald-500/15 border-emerald-500/30 text-emerald-300'
                    }`}>
                      {pracScenario.is_mock
                        ? (isDe ? '📋 Demo-Modus' : '📋 Demo Modu')
                        : `⚡ ${(pracScenario.provider || ai.provider).toUpperCase()}`}
                    </span>
                    <span className="px-2.5 py-1 rounded-lg bg-slate-800 text-xs font-bold text-slate-300">
                      {pracScenario.urgency === 'emergency' ? '🚨 NOTFALL' : '📅 ELEKTIV'}
                    </span>
                  </div>
                </div>
                <p className="text-xs text-slate-200">{pracScenario.patient_summary}</p>
                <div className="text-xs text-teal-300 font-mono bg-slate-950/70 border border-slate-800 rounded-xl px-3 py-2">
                  {pracScenario.vitals_baseline}
                </div>
              </div>

              {/* Aşama Seçici */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {(pracScenario.phases || []).map((ph, idx) => {
                  const hasInput = !!(pracActions[ph.phase_id] || '').trim();
                  return (
                    <button
                      key={ph.phase_id}
                      onClick={() => setActivePhaseIdx(idx)}
                      className={`p-2.5 rounded-xl border text-start transition-all ${
                        activePhaseIdx === idx
                          ? 'bg-teal-600/25 border-teal-500 text-teal-200'
                          : hasInput
                            ? 'bg-emerald-950/20 border-emerald-500/30 text-emerald-300'
                            : 'bg-slate-900/80 border-slate-800 text-slate-400'
                      }`}
                    >
                      <div className="text-[10px] font-bold uppercase">
                        {isDe ? `Phase ${idx + 1}` : `Aşama ${idx + 1}`}
                      </div>
                      <div className="text-xs font-semibold truncate">{ph.title}</div>
                    </button>
                  );
                })}
              </div>

              {/* Aktif Aşama */}
              {pracScenario.phases?.[activePhaseIdx] && (
                <div className="rounded-2xl bg-slate-900/90 border border-slate-800 p-5 space-y-4">
                  {(() => {
                    const ph = pracScenario.phases[activePhaseIdx];
                    return (
                      <>
                        <div className="text-base font-bold text-slate-100">{ph.title}</div>
                        <div className="text-xs sm:text-sm text-slate-200 bg-slate-950/70 border border-slate-800 rounded-xl p-3.5 leading-relaxed whitespace-pre-line">
                          {ph.situation_prompt}
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {(ph.critical_checkpoints || []).map((cp, i) => (
                            <span
                              key={i}
                              className="px-2.5 py-1 rounded-lg bg-amber-500/10 border border-amber-500/25 text-amber-300 text-[11px] font-semibold"
                            >
                              ✓ {cp}
                            </span>
                          ))}
                        </div>
                        <textarea
                          rows={5}
                          value={pracActions[ph.phase_id] || ''}
                          onChange={(e) =>
                            setPracActions((p) => ({ ...p, [ph.phase_id]: e.target.value }))
                          }
                          placeholder={
                            isDe
                              ? 'Beschreiben Sie Ihr konkretes praktisches Vorgehen Schritt für Schritt...'
                              : 'Bu aşamada yapacağınız tüm pratik adımları sırasıyla yazın...'
                          }
                          className="w-full bg-slate-950 border border-slate-700 rounded-xl p-3 text-xs text-slate-100 focus:outline-none focus:border-teal-500"
                        />

                        <div className="flex items-center justify-between pt-2">
                          <button
                            disabled={activePhaseIdx === 0}
                            onClick={() => setActivePhaseIdx((i) => Math.max(0, i - 1))}
                            className="px-3.5 py-2 rounded-xl bg-slate-800 disabled:opacity-40 text-xs font-bold text-slate-200"
                          >
                            ← {isDe ? 'Zurück' : 'Önceki'}
                          </button>

                          {activePhaseIdx < pracScenario.phases.length - 1 ? (
                            <button
                              onClick={() => setActivePhaseIdx((i) => i + 1)}
                              className="px-4 py-2 rounded-xl bg-teal-600 hover:bg-teal-500 text-xs font-bold text-white"
                            >
                              {isDe ? 'Nächste Phase →' : 'Sonraki Aşama →'}
                            </button>
                          ) : (
                            <button
                              onClick={handleEvaluatePractical}
                              disabled={pracLoading}
                              className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-xs font-black text-white"
                            >
                              {pracLoading
                                ? (isDe ? 'Wird bewertet...' : 'Değerlendiriliyor...')
                                : (isDe ? 'Situation abschließen & bewerten' : 'Durumu Bitir ve Değerlendir')}
                            </button>
                          )}
                        </div>
                      </>
                    );
                  })()}
                </div>
              )}
            </div>
          )}

          {/* PRATİK SONUÇ */}
          {pracScenario && pracResult && (
            <div className="space-y-4">
              <div
                className={`rounded-2xl border p-5 ${
                  pracResult.passed
                    ? 'bg-emerald-950/30 border-emerald-500/40'
                    : 'bg-red-950/30 border-red-500/40'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center space-x-3">
                    {pracResult.passed ? (
                      <CheckCircle2 className="w-8 h-8 text-emerald-400" />
                    ) : (
                      <XCircle className="w-8 h-8 text-red-400" />
                    )}
                    <div>
                      <div className="text-lg font-black text-slate-100">
                        {isDe ? 'Note' : 'Pratik Notu'}: {pracResult.overall_grade} ({pracResult.grade_label})
                      </div>
                      <div className={`text-xs font-bold ${pracResult.passed ? 'text-emerald-300' : 'text-red-300'}`}>
                        {pracResult.passed
                          ? (isDe ? 'SITUATION BESTANDEN (≤ 4,0)' : 'DURUM GEÇİLDİ (≤ 4,0)')
                          : (isDe ? 'NICHT BESTANDEN (> 4,0)' : 'KALDI (> 4,0)')}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => setShowModelInResult((s) => !s)}
                      className="px-3 py-2 rounded-xl bg-slate-800 text-xs font-semibold text-slate-200"
                    >
                      {showModelInResult ? (isDe ? 'Muster ausblenden' : 'Örnekleri Gizle') : (isDe ? 'Muster zeigen' : 'Örnekleri Göster')}
                    </button>
                    <button
                      onClick={() => handleGeneratePractical()}
                      disabled={pracLoading}
                      className="px-3.5 py-2 rounded-xl bg-teal-600 disabled:opacity-50 text-xs font-bold text-white"
                    >
                      {isDe ? 'Neue Situation' : 'Yeni Durum'}
                    </button>
                  </div>
                </div>

                <SafetyAlerts items={pracResult.safety_alerts} isDe={isDe} />

                <p className="text-xs text-slate-200 mt-3">{pracResult.overall_feedback}</p>
              </div>

              {(pracScenario.phases || []).map((ph) => {
                const ev = (pracResult.phase_evaluations || []).find((x) => x.phase_id === ph.phase_id);
                return (
                  <div key={ph.phase_id} className="rounded-2xl bg-slate-900/90 border border-slate-800 p-4 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-teal-300">{ph.title}</span>
                      {ev?.grade != null && (
                        <span
                          className={`px-2 py-0.5 rounded-md text-xs font-bold ${
                            ev.grade <= 4.0 ? 'bg-emerald-500/15 text-emerald-300' : 'bg-red-500/15 text-red-300'
                          }`}
                        >
                          {isDe ? 'Note' : 'Not'}: {ev.grade}{ev.score_percent != null && ` (${ev.score_percent}%)`}
                        </span>
                      )}
                    </div>
                    {ev && <div className="text-xs text-slate-300">{ev.feedback}</div>}
                    {showModelInResult && (
                      <div className="rounded-xl bg-slate-950/80 border border-slate-800 p-3 text-xs text-teal-200 whitespace-pre-line">
                        <span className="font-bold text-teal-400">
                          {isDe ? 'Ideales Vorgehen: ' : 'İdeal Uygulama: '}
                        </span>
                        {ph.model_action}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
