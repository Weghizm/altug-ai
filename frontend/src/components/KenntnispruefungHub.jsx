import React, { useState, useEffect } from 'react';
import { apiFetch } from '../api';
import {
  Award, Calendar, CheckCircle2, XCircle, Clock, Stethoscope,
  Activity, ShieldAlert, Sparkles, ChevronRight, RotateCcw,
  Trash2, Eye, EyeOff, BookOpen, AlertTriangle, ClipboardCheck
} from 'lucide-react';

export default function KenntnispruefungHub({ lang = 'tr', documents = [], selectedDocId, providerKeys, onSettingsChanged }) {
  const isDe = lang === 'de';

  const [subMode, setSubMode] = useState('overview'); // 'overview' | 'oral' | 'practical'
  const [curriculum, setCurriculum] = useState(null);
  const [progress, setProgress] = useState(null);
  const [attempts, setAttempts] = useState([]);
  const [loadingInit, setLoadingInit] = useState(true);

  // Shared generation options
  const [examLang, setExamLang] = useState(lang);
  const [docIds, setDocIds] = useState(selectedDocId ? [selectedDocId] : []);

  // Oral exam states
  const [focusKb, setFocusKb] = useState('ALL');
  const [oralTopic, setOralTopic] = useState('');
  const [oralCase, setOralCase] = useState(null);
  const [oralStep, setOralStep] = useState('prep'); // 'prep' | 'exam' | 'result'
  const [oralSummary, setOralSummary] = useState('');
  const [oralAnswers, setOralAnswers] = useState({});
  const [oralResult, setOralResult] = useState(null);
  const [oralLoading, setOralLoading] = useState(false);
  const [showHints, setShowHints] = useState({});
  const [prepSeconds, setPrepSeconds] = useState(0);

  // Practical exam states
  const [pracDomain, setPracDomain] = useState('viszeral_gefaess');
  const [pracUrgency, setPracUrgency] = useState('elective');
  const [pracTopic, setPracTopic] = useState('');
  const [pracScenario, setPracScenario] = useState(null);
  const [activePhaseIdx, setActivePhaseIdx] = useState(0);
  const [pracActions, setPracActions] = useState({});
  const [pracResult, setPracResult] = useState(null);
  const [pracLoading, setPracLoading] = useState(false);
  const [showModelInResult, setShowModelInResult] = useState(true);
  const [translating, setTranslating] = useState(false);

  // V2 Çoklu Yapay Zeka Sağlayıcı Ayarları (NVIDIA NIM, Gemini, Groq, OpenRouter, OpenAI)
  const PROVIDER_MODELS = {
    nvidia: [
      { id: 'meta/llama-3.3-70b-instruct', label: 'Meta Llama 3.3 70B Instruct (Önerilen)' },
      { id: 'meta/llama-3.1-70b-instruct', label: 'Meta Llama 3.1 70B Instruct' },
      { id: 'meta/llama-3.1-8b-instruct', label: 'Meta Llama 3.1 8B Instruct (Hızlı)' },
      { id: 'nvidia/llama-3.1-nemotron-70b-instruct', label: 'NVIDIA Nemotron 70B Instruct' },
      { id: 'qwen/qwen2.5-72b-instruct', label: 'Qwen 2.5 72B Instruct' },
    ],
    gemini: [
      { id: 'gemini-3.8-flash', label: 'Gemini 3.8 Flash (Önerilen)' },
      { id: 'gemini-3.5-flash-lite', label: 'Gemini 3.5 Flash Lite (Yüksek Kota)' },
      { id: 'gemini-3.6-flash', label: 'Gemini 3.6 Flash' },
      { id: 'gemini-helium', label: 'Gemini Helium' },
    ],
    groq: [
      { id: 'llama-3.3-70b-versatile', label: 'Llama 3.3 70B Versatile (Önerilen)' },
      { id: 'llama-3.1-8b-instant', label: 'Llama 3.1 8B Instant (Ultra Hızlı)' },
      { id: 'meta-llama/llama-4-scout-17b-16e-instruct', label: 'Llama 4 Scout 17B' },
      { id: 'qwen/qwen3-32b', label: 'Qwen 3 32B' },
    ],
    openrouter: [
      { id: 'meta-llama/llama-3.3-70b-instruct:free', label: 'Llama 3.3 70B (Free)' },
      { id: 'google/gemini-2.5-flash', label: 'Gemini 2.5 Flash (OpenRouter)' },
    ],
    openai: [
      { id: 'gpt-4o-mini', label: 'GPT-4o Mini' },
      { id: 'gpt-4.1-mini', label: 'GPT-4.1 Mini' },
    ],
  };

  const [v2Provider, setV2Provider] = useState(() => localStorage.getItem('altug_v2_provider') || 'gemini');
  const [v2Model, setV2Model] = useState(() => {
    const saved = localStorage.getItem('altug_v2_model') || 'gemini-3.5-flash-lite';
    return ['gemini-3.8-pro', 'gemini-2.5-flash', 'gemini-2.5-pro'].includes(saved) ? 'gemini-3.5-flash-lite' : saved;
  });
  const [v2ApiKey, setV2ApiKey] = useState('');
  const [savingKey, setSavingKey] = useState(false);
  const [showAiPanel, setShowAiPanel] = useState(false);
  const hasProviderKey = Boolean(providerKeys?.[v2Provider]);

  const [errorMsg, setErrorMsg] = useState('');

  const getSavedApiKey = () => {
    try {
      return v2ApiKey.trim() || undefined;
    } catch {
      return undefined;
    }
  };

  const safeJson = async (res) => {
    const text = await res.text();
    try {
      return JSON.parse(text);
    } catch {
      throw new Error(`Sunucu yanıtı (${res.status}): ${text.slice(0, 120)}`);
    }
  };

  const buildAiPayload = () => {
    const key = getSavedApiKey();
    return { ...(key ? { api_key: key } : {}), provider: v2Provider, model_name: v2Model };
  };
  // Anahtar sunucudaki kullanıcı ayarlarına yazılır; tarayıcı deposunda tutulmaz.
  const handleStoreKey = async (e) => {
    e.preventDefault();
    const key = v2ApiKey.trim();
    if (!key) return;
    setSavingKey(true);
    setErrorMsg('');
    try {
      const res = await apiFetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider: v2Provider, provider_api_key: key }),
      });
      const data = await safeJson(res);
      if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : `HTTP ${res.status}`);
      await onSettingsChanged?.();
      setV2ApiKey('');
      setShowAiPanel(false);
    } catch (err) {
      setErrorMsg((isDe ? 'Schlüssel nicht gespeichert: ' : 'Anahtar kaydedilemedi: ') + err.message);
    } finally {
      setSavingKey(false);
    }
  };

  const showRequestError = (res, data, fallback) => {
    if (res.status === 503 && providerKeys && !hasProviderKey && !v2ApiKey.trim()) {
      const name = v2Provider === 'nvidia' ? 'NVIDIA NIM' : v2Provider.toUpperCase();
      setShowAiPanel(true);
      setErrorMsg(isDe
        ? `Kein API-Schlüssel für ${name} gespeichert. Bitte im Feld oben eintragen und speichern.`
        : `${name} için kayıtlı API anahtarı yok. Yukarıdaki panele yapıştırıp Kaydet'e basın.`);
      return;
    }
    setErrorMsg(data.detail || fallback);
  };

  const handleSaveV2Ai = (nextProvider, nextModel, nextKey) => {
    setV2Provider(nextProvider);
    setV2Model(nextModel);
    setV2ApiKey(nextKey);
    try {
      localStorage.setItem('altug_v2_provider', nextProvider);
      localStorage.setItem('altug_v2_model', nextModel);
    } catch {}
  };

  const handleExamLangChange = async (newLang) => {
    setExamLang(newLang);
    if (!oralCase && !pracScenario) return;

    setTranslating(true);
    setErrorMsg('');
    try {
      if (oralCase && oralCase.language !== newLang) {
        const res = await apiFetch('/api/kp/oral/translate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ data: oralCase, target_language: newLang, ...buildAiPayload() }),
        });
        const d = await safeJson(res);
        if (d.success && d.case) {
          setOralCase(d.case);
          if (d.case.ai_error) setErrorMsg(`AI Çeviri Uyarısı: ${d.case.ai_error}`);
        } else {
          showRequestError(res, d, 'Çeviri yapılamadı.');
        }
      }
      if (pracScenario && pracScenario.language !== newLang) {
        const res = await apiFetch('/api/kp/practical/translate', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ data: pracScenario, target_language: newLang, ...buildAiPayload() }),
        });
        const d = await safeJson(res);
        if (d.success && d.scenario) {
          setPracScenario(d.scenario);
          if (d.scenario.ai_error) setErrorMsg(`AI Çeviri Uyarısı: ${d.scenario.ai_error}`);
        } else {
          showRequestError(res, d, 'Çeviri yapılamadı.');
        }
      }
    } catch (err) {
      setErrorMsg('Çeviri hatası: ' + err.message);
    } finally {
      setTranslating(false);
    }
  };

  useEffect(() => {
    if (lang && lang !== examLang) {
      handleExamLangChange(lang);
    }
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
      }
    } catch (err) {
      console.error('KP müfredatı yüklenemedi:', err);
    } finally {
      setLoadingInit(false);
    }
  };

  useEffect(() => {
    fetchCurriculum();
  }, []);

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
    const targetKb = kbOverride || focusKb;
    if (kbOverride) setFocusKb(kbOverride);
    setSubMode('oral');
    setOralLoading(true);
    setErrorMsg('');
    setOralResult(null);
    setOralSummary('');
    setOralAnswers({});
    setShowHints({});
    setPrepSeconds(0);
    try {
      const res = await apiFetch('/api/kp/oral/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          focus_kb: targetKb,
          custom_topic: oralTopic,
          doc_ids: docIds,
          language: examLang,
          ...buildAiPayload(),
        }),
      });
      const data = await safeJson(res);
      if (data.success && data.case) {
        setOralCase(data.case);
        setOralStep('prep');
        if (data.case.ai_error) {
          setErrorMsg(`Gemini API Hatası (Demo moda geçildi): ${data.case.ai_error}`);
          if (!hasProviderKey && !getSavedApiKey()) setShowAiPanel(true);
        }
      } else {
        showRequestError(res, data, 'Sözlü vaka oluşturulamadı.');
      }
    } catch (err) {
      setErrorMsg('Sunucu hatası: ' + err.message);
    } finally {
      setOralLoading(false);
    }
  };

  const handleEvaluateOral = async () => {
    if (!oralCase) return;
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
          ...buildAiPayload(),
        }),
      });
      const data = await safeJson(res);
      if (data.success && data.evaluation) {
        setOralResult(data.evaluation);
        setOralStep('result');
        fetchCurriculum();
      } else {
        showRequestError(res, data, 'Değerlendirme yapılamadı.');
      }
    } catch (err) {
      setErrorMsg('Sunucu hatası: ' + err.message);
    } finally {
      setOralLoading(false);
    }
  };

  // ---------------- PRACTICAL HANDLERS ----------------
  const handleGeneratePractical = async (domainOverride = null) => {
    const targetDomain = domainOverride || pracDomain;
    if (domainOverride) setPracDomain(domainOverride);
    setSubMode('practical');
    setPracLoading(true);
    setErrorMsg('');
    setPracResult(null);
    setPracActions({});
    setActivePhaseIdx(0);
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
          ...buildAiPayload(),
        }),
      });
      const data = await safeJson(res);
      if (data.success && data.scenario) {
        setPracScenario(data.scenario);
        if (data.scenario.ai_error) {
          setErrorMsg(`Gemini API Hatası (Demo moda geçildi): ${data.scenario.ai_error}`);
          if (!hasProviderKey && !getSavedApiKey()) setShowAiPanel(true);
        }
      } else {
        showRequestError(res, data, 'Pratik senaryo oluşturulamadı.');
      }
    } catch (err) {
      setErrorMsg('Sunucu hatası: ' + err.message);
    } finally {
      setPracLoading(false);
    }
  };

  const handleEvaluatePractical = async () => {
    if (!pracScenario) return;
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
          ...buildAiPayload(),
        }),
      });
      const data = await safeJson(res);
      if (data.success && data.evaluation) {
        setPracResult(data.evaluation);
        fetchCurriculum();
      } else {
        showRequestError(res, data, 'Pratik değerlendirme yapılamadı.');
      }
    } catch (err) {
      setErrorMsg('Sunucu hatası: ' + err.message);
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

  const kbs = curriculum?.oral_kompetenzbereiche || [];
  const domains = curriculum?.practical_domains || [];

  const passedPracticalDomainsCount = domains.filter(
    (d) => (progress?.practical_stats?.[d.id]?.passed_count || 0) > 0
  ).length;

  return (
    <div className="space-y-6 pb-16">
      {/* ÜST BANNER: RP STUTTGART & SINAV TAKVİMİ */}
      <div className="rounded-2xl bg-gradient-to-br from-slate-900 via-slate-900 to-teal-950/50 border border-teal-500/30 p-5 shadow-xl">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div className="space-y-1.5">
            <div className="inline-flex items-center space-x-2 px-2.5 py-1 rounded-full bg-teal-500/15 border border-teal-500/30 text-teal-300 text-[11px] font-bold">
              <Award className="w-3.5 h-3.5" />
              <span>RP Stuttgart (Ref. 98) • ATA-OTA-APrV §§ 66, 68–69</span>
            </div>
            <h1 className="text-xl sm:text-2xl font-black text-slate-100">
              {isDe
                ? 'ATA Kenntnisprüfung – Prüfungstrainer'
                : 'ATA Kenntnisprüfung – Denklik Sınavı Merkezi'}
            </h1>
            <p className="text-xs text-slate-400">
              {isDe
                ? 'Staatliche Anerkennungsprüfung • Bestehensgrenze: Note ≤ 4,0 (ausreichend) in beiden Teilen'
                : 'Denklik Sınavı Yönetmeliği • Geçme Barajı: Sözlü ve Pratik bölümlerde en az 4,0 (ausreichend)'}
            </p>
          </div>

          <div className="grid grid-cols-2 gap-2.5 shrink-0">
            <div className="rounded-xl bg-slate-950/80 border border-slate-800 px-3.5 py-2.5">
              <div className="flex items-center space-x-1.5 text-[11px] text-indigo-400 font-semibold">
                <Activity className="w-3.5 h-3.5" />
                <span>{isDe ? 'Praktischer Teil' : 'Pratik Bölüm'}</span>
              </div>
              <div className="text-sm font-black text-slate-100 mt-0.5">
                {isDe ? '2 von 4 Bereichen' : '4 Alandan 2 Durum'}
              </div>
              <div className="text-[11px] text-slate-400">
                {isDe ? 'max. 120 Min. / Situation' : 'durum başına maks. 120 dk'}
              </div>
            </div>

            <div className="rounded-xl bg-slate-950/80 border border-slate-800 px-3.5 py-2.5">
              <div className="flex items-center space-x-1.5 text-[11px] text-teal-400 font-semibold">
                <Clock className="w-3.5 h-3.5" />
                <span>{isDe ? 'Mündlicher Teil' : 'Sözlü Bölüm'}</span>
              </div>
              <div className="text-sm font-black text-slate-100 mt-0.5">45–60 Min.</div>
              <div className="text-[11px] text-slate-400">
                {isDe ? '5 Kompetenzbereiche' : '5 Yetkinlik Alanı'}
              </div>
            </div>
          </div>
        </div>

        {/* ALT MOD SEÇİCİ */}
        <div className="mt-4 pt-4 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => setSubMode('overview')}
              className={`px-3.5 py-2 rounded-xl text-xs font-bold transition-all ${
                subMode === 'overview'
                  ? 'bg-teal-500 text-slate-950 shadow-lg shadow-teal-500/20'
                  : 'bg-slate-800/80 text-slate-300 hover:bg-slate-800'
              }`}
            >
              {isDe ? '📋 Prüfungsstruktur & Übersicht' : '📋 Sınav Yapısı & İlerleme'}
            </button>
            <button
              onClick={() => setSubMode('oral')}
              className={`px-3.5 py-2 rounded-xl text-xs font-bold transition-all ${
                subMode === 'oral'
                  ? 'bg-blue-500 text-white shadow-lg shadow-blue-500/20'
                  : 'bg-slate-800/80 text-slate-300 hover:bg-slate-800'
              }`}
            >
              {isDe ? '🗣️ Mündliche Prüfung (45–60 Min.)' : '🗣️ Sözlü Sınav (Fallbeispiel)'}
            </button>
            <button
              onClick={() => setSubMode('practical')}
              className={`px-3.5 py-2 rounded-xl text-xs font-bold transition-all ${
                subMode === 'practical'
                  ? 'bg-indigo-500 text-white shadow-lg shadow-indigo-500/20'
                  : 'bg-slate-800/80 text-slate-300 hover:bg-slate-800'
              }`}
            >
              {isDe ? '🏥 Praktische Prüfung (2/4 Bereiche)' : '🏥 Pratik Sınav (4 Cerrahi Alan)'}
            </button>
          </div>

          <div className="flex items-center space-x-2">
            {documents.length > 0 && (
              <details className="relative">
                <summary className="cursor-pointer rounded-xl border border-slate-700 px-3 py-2 text-xs">
                  {isDe ? 'Lehrbücher' : 'Kitaplar'} ({docIds.length})
                </summary>
                <div className="absolute right-0 z-20 mt-2 max-h-72 w-72 overflow-auto rounded-xl border border-slate-700 bg-slate-950 p-3">
                  <p className="mb-2 text-xs text-slate-400">{isDe ? 'Bis zu 5 Quellen wählen' : 'En fazla 5 kaynak seçin'}</p>
                  {documents.map(d => (
                    <label key={d.id} className="flex items-start gap-2 py-1 text-xs">
                      <input type="checkbox" checked={docIds.includes(d.id)}
                        disabled={!docIds.includes(d.id) && docIds.length >= 5}
                        onChange={() => setDocIds(ids => ids.includes(d.id) ? ids.filter(id => id !== d.id) : [...ids, d.id])} />
                      <span>{d.filename}</span>
                    </label>
                  ))}
                  <button type="button" className="mt-2 text-xs text-blue-300" onClick={() => setDocIds([])}>
                    {isDe ? 'Auswahl löschen' : 'Seçimi temizle'}
                  </button>
                </div>
              </details>
            )}
            <select
              value={examLang}
              disabled={translating}
              onChange={(e) => handleExamLangChange(e.target.value)}
              className="bg-slate-950 border border-slate-700 rounded-xl px-2.5 py-1.5 text-xs text-slate-200 font-semibold disabled:opacity-50"
            >
              <option value="de">🇩🇪 Deutsch</option>
              <option value="tr">🇹🇷 Türkçe</option>
            </select>
            <button
              onClick={() => setShowAiPanel((s) => !s)}
              className={`px-2.5 py-1.5 rounded-xl text-xs font-bold border transition-all ${
                hasProviderKey || v2ApiKey.trim()
                  ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300'
                  : 'bg-amber-500/15 border-amber-500/40 text-amber-300'
              }`}
            >
              ⚡ {v2Provider === 'nvidia' ? 'NVIDIA NIM' : v2Provider.toUpperCase()}
            </button>
            {translating && (
              <span className="text-[11px] font-bold text-teal-300 animate-pulse">
                {examLang === 'de' ? 'Wird übersetzt...' : 'Çevriliyor...'}
              </span>
            )}
          </div>
        </div>
      </div>

      {showAiPanel && (
        <div className="rounded-2xl bg-slate-900/95 border border-emerald-500/30 p-4 space-y-3 shadow-lg">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-xs font-bold text-emerald-300">
                ⚡ V2 Çoklu Yapay Zeka Motoru (NVIDIA NIM / Groq / OpenAI / Gemini)
              </h3>
              <p className="text-[11px] text-slate-400">
                NVIDIA NIM için <span className="text-emerald-300">build.nvidia.com</span> üzerinden aldığın <code className="text-slate-200">nvapi-...</code> anahtarını yapıştırıp istediğin modeli seçebilirsin.
              </p>
            </div>
            <button
              onClick={() => setShowAiPanel(false)}
              className="text-xs text-slate-400 hover:text-white px-2 py-1 rounded-lg bg-slate-800"
            >
              Kapat
            </button>
          </div>

          <form onSubmit={handleStoreKey} className="grid grid-cols-1 md:grid-cols-4 gap-2.5">
            <select
              value={v2Provider}
              onChange={(e) => {
                const p = e.target.value;
                const firstModel = PROVIDER_MODELS[p]?.[0]?.id || '';
                handleSaveV2Ai(p, firstModel, '');
              }}
              className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-100 font-semibold"
            >
              <option value="nvidia">🟢 NVIDIA NIM (build.nvidia.com)</option>
              <option value="groq">🟠 Groq (gsk_...)</option>
              <option value="openrouter">🟣 OpenRouter (sk-or-...)</option>
              <option value="openai">⚪ OpenAI (sk-...)</option>
              <option value="gemini">🔵 Google Gemini</option>
            </select>

            <select
              value={v2Model}
              onChange={(e) => handleSaveV2Ai(v2Provider, e.target.value, v2ApiKey)}
              className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-100"
            >
              {(PROVIDER_MODELS[v2Provider] || []).map((m) => (
                <option key={m.id} value={m.id}>{m.label}</option>
              ))}
            </select>

            <input
              type="password"
              value={v2ApiKey}
              onChange={(e) => handleSaveV2Ai(v2Provider, v2Model, e.target.value)}
              autoComplete="off"
              placeholder={
                hasProviderKey
                  ? (isDe ? '✓ Schlüssel gespeichert (zum Ändern eingeben)' : '✓ Anahtar kayıtlı (değiştirmek için yapıştır)')
                  : v2Provider === 'nvidia'
                  ? 'nvapi-... anahtarını yapıştır'
                  : v2Provider === 'groq'
                    ? 'gsk_... anahtarını yapıştır'
                    : 'API anahtarını yapıştır'
              }
              className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-emerald-500"
            />
            <button
              type="submit"
              disabled={savingKey || !v2ApiKey.trim()}
              className="rounded-xl bg-emerald-600 hover:bg-emerald-500 px-3 py-2 text-xs font-bold text-white disabled:opacity-40"
            >
              {savingKey ? (isDe ? 'Speichert...' : 'Kaydediliyor...') : (isDe ? 'Schlüssel speichern' : 'Anahtarı Kaydet')}
            </button>
          </form>
        </div>
      )}

      {errorMsg && (
        <div className="rounded-xl bg-red-950/60 border border-red-500/40 p-3.5 text-xs text-red-200 flex items-center space-x-2">
          <AlertTriangle className="w-4 h-4 text-red-400 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* ==================== 1. OVERVIEW / DEFIZITBESCHEID ==================== */}
      {subMode === 'overview' && (
        <div className="space-y-6">
          {loadingInit ? (
            <div className="text-center py-12 text-xs text-slate-400">
              {isDe ? 'Lade Defizitbescheid-Daten...' : 'Denklik bildirimi verileri yükleniyor...'}
            </div>
          ) : (
            <>
              {/* ÖZET KARTLARI */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="rounded-2xl bg-slate-900/90 border border-slate-800 p-4">
                  <div className="text-xs text-slate-400 font-medium">
                    {isDe ? 'Mündliche Simulationen' : 'Sözlü Sınav Denemeleri'}
                  </div>
                  <div className="text-2xl font-black text-blue-400 mt-1">
                    {progress?.oral_passed_count || 0} / {progress?.oral_count || 0}{' '}
                    <span className="text-xs font-semibold text-slate-400">
                      {isDe ? 'bestanden' : 'geçti'}
                    </span>
                  </div>
                </div>

                <div className="rounded-2xl bg-slate-900/90 border border-slate-800 p-4">
                  <div className="text-xs text-slate-400 font-medium">
                    {isDe ? 'Praktische Bereiche (Ziel: 2/4)' : 'Pratik Alanlar (Hedef: 2/4)'}
                  </div>
                  <div className="text-2xl font-black text-indigo-400 mt-1">
                    {passedPracticalDomainsCount} / 4{' '}
                    <span className="text-xs font-semibold text-slate-400">
                      {isDe ? 'Bereiche bestanden' : 'alan geçildi'}
                    </span>
                  </div>
                </div>

                <div className="rounded-2xl bg-slate-900/90 border border-slate-800 p-4">
                  <div className="text-xs text-slate-400 font-medium">
                    {isDe ? 'Prüfungsformat (ATA-OTA-APrV)' : 'Sınav Formatı (ATA-OTA-APrV)'}
                  </div>
                  <div className="text-sm font-bold text-teal-300 mt-1.5">
                    {isDe ? 'Kein schriftlicher Teil' : 'Yazılı Sınav Yok'}
                  </div>
                  <div className="text-[11px] text-slate-500 mt-0.5">
                    {isDe ? 'Mündlich (Fallbeispiel) + Praktisch' : 'Sözlü (Fallbeispiel) + Pratik'}
                  </div>
                </div>
              </div>

              {/* 5 KOMPETENZBEREICHE */}
              <div className="rounded-2xl bg-slate-900/90 border border-slate-800 p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-base font-bold text-slate-100">
                      {isDe
                        ? 'Mündlicher Teil: 5 Kompetenzbereiche (§ 69 ATA-OTA-APrV)'
                        : 'Sözlü Bölüm: 5 Yetkinlik Alanı (§ 69 ATA-OTA-APrV)'}
                    </h2>
                    <p className="text-xs text-slate-400">
                      {isDe
                        ? 'Theoretischer Referenzumfang: 450 Std. verteilt auf diese 5 Bereiche'
                        : 'Teorik referans kapsamı (450 saat) bu 5 yetkinlik alanına göre değerlendirilir'}
                    </p>
                  </div>
                  <button
                    onClick={() => handleGenerateOral('ALL')}
                    className="px-3.5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold flex items-center space-x-1.5"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    <span>{isDe ? 'Komplette Simulation starten' : 'Tam Sözlü Sınav Başlat'}</span>
                  </button>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                  {kbs.map((kb) => {
                    const stat = progress?.kb_stats?.[kb.id];
                    return (
                      <div
                        key={kb.id}
                        className="rounded-xl bg-slate-950/70 border border-slate-800 p-3.5 flex flex-col justify-between space-y-3"
                      >
                        <div className="space-y-1.5">
                          <div className="flex items-center justify-between">
                            <span className="px-2 py-0.5 rounded-md bg-blue-500/15 text-blue-300 text-[11px] font-bold">
                              {kb.id} • {kb.hours}h
                            </span>
                            {stat?.best_grade && (
                              <span
                                className={`text-[11px] font-bold px-2 py-0.5 rounded-md ${
                                  stat.best_grade <= 4.0
                                    ? 'bg-emerald-500/15 text-emerald-300'
                                    : 'bg-red-500/15 text-red-300'
                                }`}
                              >
                                {isDe ? 'Bestnote' : 'En İyi'}: {stat.best_grade}
                              </span>
                            )}
                          </div>
                          <div className="text-xs font-bold text-slate-200 leading-snug">
                            {isDe ? kb.title_de : kb.title_tr}
                          </div>
                          <ul className="text-[11px] text-slate-400 space-y-0.5 list-disc list-inside">
                            {kb.focus_topics.slice(0, 3).map((ft, idx) => (
                              <li key={idx} className="truncate">{ft}</li>
                            ))}
                          </ul>
                        </div>
                        <button
                          onClick={() => handleGenerateOral(kb.id)}
                          className="w-full py-1.5 rounded-lg bg-slate-800 hover:bg-blue-600/30 border border-slate-700 hover:border-blue-500/40 text-xs font-semibold text-slate-200 transition-colors"
                        >
                          {isDe ? `${kb.id} Schwerpunkt üben` : `${kb.id} Odaklı Sınav Başlat`}
                        </button>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* 4 PRAKTISCHE BEREICHE */}
              <div className="rounded-2xl bg-slate-900/90 border border-slate-800 p-5 space-y-4">
                <div>
                  <h2 className="text-base font-bold text-slate-100">
                    {isDe
                      ? 'Praktischer Teil: 4 Fachbereiche (2 davon prüfungsrelevant, max. 120 Min./Situation)'
                      : 'Pratik Bölüm: 4 Cerrahi Alan (2’si seçilir, durum başına maks. 120 dk)'}
                  </h2>
                  <p className="text-xs text-slate-400">
                    {isDe
                      ? 'Jede Situation am Patienten muss einzeln bestanden werden.'
                      : 'Gerçek hasta üzerinde yapılan her durumun ayrı ayrı geçilmesi zorunludur.'}
                  </p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {domains.map((dom) => {
                    const stat = progress?.practical_stats?.[dom.id];
                    const hasPassed = (stat?.passed_count || 0) > 0;
                    return (
                      <div
                        key={dom.id}
                        className={`rounded-xl border p-4 flex flex-col justify-between space-y-3 ${
                          hasPassed
                            ? 'bg-emerald-950/20 border-emerald-500/30'
                            : 'bg-slate-950/70 border-slate-800'
                        }`}
                      >
                        <div className="space-y-1.5">
                          <div className="flex items-center justify-between">
                            <span className="text-xs font-black text-indigo-300">
                              {isDe ? dom.title_de : dom.title_tr}
                            </span>
                            {hasPassed ? (
                              <span className="inline-flex items-center space-x-1 text-[11px] font-bold text-emerald-400">
                                <CheckCircle2 className="w-3.5 h-3.5" />
                                <span>{isDe ? 'Bestanden' : 'Geçildi'} ({stat.best_grade})</span>
                              </span>
                            ) : (
                              <span className="text-[11px] text-slate-500">
                                {stat?.attempts ? `${stat.attempts}x` : (isDe ? 'Offen' : 'Henüz yok')}
                              </span>
                            )}
                          </div>
                          <div className="text-[11px] text-slate-400">
                            {dom.typical_ops.join(' • ')}
                          </div>
                        </div>
                        <button
                          onClick={() => handleGeneratePractical(dom.id)}
                          className="w-full py-2 rounded-lg bg-indigo-600/20 hover:bg-indigo-600/35 border border-indigo-500/30 text-xs font-bold text-indigo-200 transition-colors"
                        >
                          {isDe ? 'Praktische Situation starten' : 'Bu Alanda Pratik Vaka Başlat'}
                        </button>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* GEÇMİŞ DENEMELER */}
              {attempts.length > 0 && (
                <div className="rounded-2xl bg-slate-900/90 border border-slate-800 p-5 space-y-3">
                  <h2 className="text-sm font-bold text-slate-200">
                    {isDe ? 'Letzte Prüfungssimulationen' : 'Son Sınav Simülasyonları'}
                  </h2>
                  <div className="space-y-2">
                    {attempts.slice(0, 8).map((a) => (
                      <div
                        key={a.id}
                        className="flex items-center justify-between rounded-xl bg-slate-950/70 border border-slate-800 px-3.5 py-2.5 text-xs"
                      >
                        <div className="flex items-center space-x-3 min-w-0">
                          <span
                            className={`px-2 py-0.5 rounded-md font-bold text-[10px] uppercase ${
                              a.mode === 'oral'
                                ? 'bg-blue-500/15 text-blue-300'
                                : 'bg-indigo-500/15 text-indigo-300'
                            }`}
                          >
                            {a.mode === 'oral' ? (isDe ? 'Mündlich' : 'Sözlü') : (isDe ? 'Praktisch' : 'Pratik')}
                          </span>
                          <span className="font-semibold text-slate-200 truncate">{a.title}</span>
                        </div>
                        <div className="flex items-center space-x-3 shrink-0">
                          <span
                            className={`font-black ${
                              a.passed ? 'text-emerald-400' : 'text-red-400'
                            }`}
                          >
                            {a.grade.toFixed(1)} ({a.passed ? (isDe ? 'Bestanden' : 'Geçti') : (isDe ? 'Nicht best.' : 'Kaldı')})
                          </span>
                          <button
                            onClick={() => handleDeleteAttempt(a.id)}
                            className="text-slate-500 hover:text-red-400"
                            title="Sil"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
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
                  className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-1.5 text-xs text-slate-100"
                >
                  <option value="ALL">{isDe ? 'Alle 5 Kompetenzbereiche (Standard)' : '5 Alanın Tamamı (Standart)'}</option>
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
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-xs font-bold flex items-center space-x-2"
              >
                <Sparkles className="w-4 h-4" />
                <span>
                  {oralLoading
                    ? (isDe ? 'Fallbeispiel wird erstellt...' : 'Vaka Hazırlanıyor...')
                    : oralTopic.trim()
                      ? (isDe ? 'Gewählten Fall generieren' : 'Seçili Vakayı Üret')
                      : (isDe ? '🎲 Zufälliges Fallbeispiel' : '🎲 Rastgele Vaka Üret')}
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
                className="flex-1 bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500"
              />
              {oralTopic && (
                <button
                  onClick={() => setOralTopic('')}
                  className="px-2.5 py-1.5 rounded-xl bg-slate-800 text-[11px] text-slate-300 hover:text-white"
                >
                  🎲 {isDe ? 'Zufällig' : 'Rastgele'}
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
                      ? 'bg-blue-500/20 border-blue-500/50 text-blue-300'
                      : 'bg-slate-950/70 border-slate-800 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {chip}
                </button>
              ))}
            </div>
          </div>

          {!oralCase && !oralLoading && (
            <div className="rounded-2xl bg-slate-900/60 border border-dashed border-slate-700 p-10 text-center space-y-2">
              <BookOpen className="w-8 h-8 text-blue-400 mx-auto" />
              <div className="text-sm font-bold text-slate-200">
                {isDe
                  ? 'Mündliche Prüfung: Vorbereitungszeit → Fallbesprechung'
                  : 'Sözlü Sınav: Vaka Hazırlığı → Komisyon Görüşmesi'}
              </div>
              <p className="text-xs text-slate-400 max-w-lg mx-auto">
                {isDe
                  ? 'Klicken Sie auf "Neues Fallbeispiel generieren", um ein authentisches Prüfungsgespräch über KB 1, KB 2, KB 5, KB 6 und KB 8 zu starten.'
                  : 'KB 1, KB 2, KB 5, KB 6 ve KB 8 alanlarını kapsayan gerçekçi bir komisyon görüşmesi başlatmak için yukarıdaki butona tıklayın.'}
              </p>
            </div>
          )}

          {oralCase && (
            <div className="space-y-5">
              {/* Vaka Kartı */}
              <div className="rounded-2xl bg-slate-900/90 border border-blue-500/30 p-5 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-bold text-blue-400 uppercase">{oralCase.setting}</span>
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
                        : `⚡ ${(oralCase.provider || v2Provider || 'AI').toUpperCase()}`}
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
                    className="w-full py-3 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-black"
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
                        <span className="px-2.5 py-1 rounded-lg bg-blue-500/15 text-blue-300 text-[11px] font-bold">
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
                        className="w-full bg-slate-950 border border-slate-700 rounded-xl p-3 text-xs text-slate-100 focus:outline-none focus:border-blue-500"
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
                        className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold text-slate-200 flex items-center space-x-1.5"
                      >
                        <RotateCcw className="w-3.5 h-3.5" />
                        <span>{isDe ? 'Neuer Fall' : 'Yeni Vaka'}</span>
                      </button>
                    </div>

                    <p className="text-xs text-slate-200 mt-3 leading-relaxed">{oralResult.overall_feedback}</p>
                  </div>

                  {/* VAKA ÖZETİ DEĞERLENDİRMESİ */}
                  {oralResult.summary_evaluation && (
                    <div className="rounded-2xl bg-slate-900/90 border border-teal-500/30 p-4 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-teal-300">
                          {isDe ? 'Bewertung: Einleitende Fallvorstellung' : 'Değerlendirme: Başlangıç Vaka Özeti (Fallvorstellung)'}
                        </span>
                        <span className="px-2 py-0.5 rounded-md bg-teal-500/15 text-teal-300 text-xs font-bold">
                          %{oralResult.summary_evaluation.score_percent}
                        </span>
                      </div>
                      <p className="text-xs text-slate-300">{oralResult.summary_evaluation.feedback}</p>
                      {oralResult.summary_evaluation.model_summary && (
                        <div className="rounded-xl bg-slate-950/80 border border-slate-800 p-3 text-xs text-teal-200">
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
                    const ev = (oralResult.kb_evaluations || []).find((x) => x.kb_id === q.kb_id);
                    return (
                      <div key={q.id || `${q.kb_id}_${idx}`} className="rounded-2xl bg-slate-900/90 border border-slate-800 p-4 space-y-2.5">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-bold text-blue-300">{q.kb_label}</span>
                          {ev && (
                            <span
                              className={`px-2 py-0.5 rounded-md text-xs font-bold ${
                                ev.grade <= 4.0 ? 'bg-emerald-500/15 text-emerald-300' : 'bg-red-500/15 text-red-300'
                              }`}
                            >
                              {isDe ? 'Note' : 'Not'}: {ev.grade} ({ev.score_percent}%)
                            </span>
                          )}
                        </div>
                        <div className="text-xs font-semibold text-slate-200">{q.question}</div>
                        {ev && <div className="text-xs text-slate-300">{ev.feedback}</div>}
                        <div className="rounded-xl bg-slate-950/80 border border-slate-800 p-3 text-xs text-teal-200">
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
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={pracDomain}
                  onChange={(e) => setPracDomain(e.target.value)}
                  className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-1.5 text-xs text-slate-100"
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
                  className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-1.5 text-xs text-slate-100"
                >
                  <option value="elective">{isDe ? 'Elektiv (Planmäßig)' : 'Elektif (Planlı)'}</option>
                  <option value="emergency">{isDe ? 'Notfall / Eilig (RSI)' : 'Acil / İvedilikli (RSI)'}</option>
                </select>
              </div>

              <button
                onClick={() => handleGeneratePractical()}
                disabled={pracLoading}
                className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-xs font-bold flex items-center space-x-2"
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
              className="w-full bg-slate-950 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:border-indigo-500"
            />
          </div>

          {!pracScenario && !pracLoading && (
            <div className="rounded-2xl bg-slate-900/60 border border-dashed border-slate-700 p-10 text-center space-y-2">
              <Stethoscope className="w-8 h-8 text-indigo-400 mx-auto" />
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
              <div className="rounded-2xl bg-slate-900/90 border border-indigo-500/30 p-5 space-y-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="text-[11px] font-bold text-indigo-400 uppercase">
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
                        : `⚡ ${(pracScenario.provider || v2Provider || 'AI').toUpperCase()}`}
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
                      className={`p-2.5 rounded-xl border text-left transition-all ${
                        activePhaseIdx === idx
                          ? 'bg-indigo-600/25 border-indigo-500 text-indigo-200'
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
                        <div className="text-xs sm:text-sm text-slate-200 bg-slate-950/70 border border-slate-800 rounded-xl p-3.5 leading-relaxed">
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
                          className="w-full bg-slate-950 border border-slate-700 rounded-xl p-3 text-xs text-slate-100 focus:outline-none focus:border-indigo-500"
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
                              className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-xs font-bold text-white"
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
                      className="px-3.5 py-2 rounded-xl bg-indigo-600 text-xs font-bold text-white"
                    >
                      {isDe ? 'Neue Situation' : 'Yeni Durum'}
                    </button>
                  </div>
                </div>

                {pracResult.safety_alerts?.length > 0 && (
                  <div className="mt-3 rounded-xl bg-red-950/60 border border-red-500/40 p-3 space-y-1">
                    <div className="text-xs font-bold text-red-300 flex items-center space-x-1.5">
                      <ShieldAlert className="w-4 h-4" />
                      <span>{isDe ? 'Patientensicherheits-Hinweise:' : 'Hasta Güvenliği Uyarıları:'}</span>
                    </div>
                    {pracResult.safety_alerts.map((a, i) => (
                      <div key={i} className="text-xs text-red-200">• {a}</div>
                    ))}
                  </div>
                )}

                <p className="text-xs text-slate-200 mt-3">{pracResult.overall_feedback}</p>
              </div>

              {(pracScenario.phases || []).map((ph) => {
                const ev = (pracResult.phase_evaluations || []).find((x) => x.phase_id === ph.phase_id);
                return (
                  <div key={ph.phase_id} className="rounded-2xl bg-slate-900/90 border border-slate-800 p-4 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-indigo-300">{ph.title}</span>
                      {ev && (
                        <span
                          className={`px-2 py-0.5 rounded-md text-xs font-bold ${
                            ev.grade <= 4.0 ? 'bg-emerald-500/15 text-emerald-300' : 'bg-red-500/15 text-red-300'
                          }`}
                        >
                          {isDe ? 'Note' : 'Not'}: {ev.grade} ({ev.score_percent}%)
                        </span>
                      )}
                    </div>
                    {ev && <div className="text-xs text-slate-300">{ev.feedback}</div>}
                    {showModelInResult && (
                      <div className="rounded-xl bg-slate-950/80 border border-slate-800 p-3 text-xs text-teal-200">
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
