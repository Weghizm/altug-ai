import React, { useState, useEffect, useRef } from 'react';
import Navbar from './components/Navbar';
import AdminPanel from './components/AdminPanel';
import AuthScreen from './components/AuthScreen';
import PdfUploader from './components/PdfUploader';
import TopicSelector from './components/TopicSelector';
import QuizConfig from './components/QuizConfig';
import QuizPlayer from './components/QuizPlayer';
import QuizResult from './components/QuizResult';
import SavedQuizzes from './components/SavedQuizzes';
import HistoryResults from './components/HistoryResults';
import SettingsModal from './components/SettingsModal';
import AiChat from './components/AiChat';
import DoctorArea from './components/DoctorArea';
import KenntnispruefungHub from './components/KenntnispruefungHub';
import { Loader2, Sparkles, BookOpen, AlertCircle, ArrowRight, ShieldCheck, CheckCircle2 } from 'lucide-react';
import { translations } from './i18n';
import { restoreDeviceKeys, sharedAiPayload } from './aiSettings';
import ErrorBoundary from './components/ErrorBoundary';
import { deleteDeviceBook, saveDeviceBook, syncDeviceBooks, usesDeviceBooks } from './deviceBooks';
import { apiFetch, errorDetail, getAuthToken, getAuthUser, setAuthUser, clearAuthSession, startGuestSession, saveRecordsOnDevice } from './api';
import { clearDrafts, useDraft } from './useDraft';
import { loadLanguage, tx } from './i18nRuntime';

export default function App({ initialLang = 'tr' }) {
  const [lang, setLang] = useState(initialLang); // 'tr' | 'de' | 'en' | 'fa' | 'ar'
  const changeLang = (next) => loadLanguage(next).then(
    () => setLang(next),
    () => setErrorMessage('Dil yüklenemedi. Bağlantınızı kontrol edip tekrar deneyin.'),
  );
  const t = translations[lang] || translations.tr;

  const [currentUser, setCurrentUser] = useState(() => getAuthUser());
  // Oturumu olan misafir beklemez; oturum geçersizse istekler kendiliğinden yenisini açar.
  const [authChecked, setAuthChecked] = useState(() => Boolean(getAuthToken()) && getAuthUser()?.role === 'guest');
  const [isWaking, setIsWaking] = useState(false);
  const [authError, setAuthError] = useState(false);
  // Eski hesaplar (ör. yerel yönetici) adresin sonuna #giris ekleyerek girebilir.
  const [showLogin, setShowLogin] = useState(() => window.location.hash === '#giris');

  const [activeTab, setActiveTab] = useState('kp'); // 'kp' (Sınavlar), 'create', 'chat', 'documents', 'quizzes', 'player', 'result'
  
  // Data States
  const [documents, setDocuments] = useState([]);
  const [selectedDocId, setSelectedDocId] = useState(null);
  const [selectedTopicIds, setSelectedTopicIds] = useState([]);
  const [customTopic, setCustomTopic] = useState('');
  
  // Quiz Generator Configs
  const [questionCount, setQuestionCount] = useState(5);
  const [difficulty, setDifficulty] = useState('Orta');
  const [questionStyle, setQuestionStyle] = useState('klinik');
  const [questionType, setQuestionType] = useState('mcq'); // 'mcq' | 'classic'
  
  // Running Quiz & Results
  const [currentQuiz, setCurrentQuiz] = useDraft('acik-test', null);
  const [quizRun, setQuizRun] = useDraft('acik-test-no', 0); // 0: çözülmekte olan test yok
  const [currentResult, setCurrentResult] = useState(null);
  const [quizzes, setQuizzes] = useState([]);
  const [results, setResults] = useState([]);
  
  // App Settings & Modals
  const [settings, setSettings] = useState(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [infoBanner, setInfoBanner] = useState('');
  const [bookSync, setBookSync] = useState(null); // { index, total } | null

  // Oturum yenilenince seçili kitap, geri yüklendikten sonra yeniden seçilir.
  const lastDocIdRef = useRef(null);
  useEffect(() => {
    if (selectedDocId) lastDocIdRef.current = selectedDocId;
  }, [selectedDocId]);

  const openSession = async () => {
    setAuthError(false);
    if (getAuthUser()?.role !== 'guest') setAuthChecked(false);
    const waking = setTimeout(() => setIsWaking(true), 2500);
    try {
      let user = null;
      if (getAuthToken()) {
        const res = await apiFetch('/api/auth/me');
        user = res.ok ? (await res.json()).user : null;
      } else {
        user = await startGuestSession();
      }
      if (user) setAuthUser(user);
      setCurrentUser(user);
    } catch {
      setAuthError(true);
    } finally {
      clearTimeout(waking);
      setIsWaking(false);
      setAuthChecked(true);
    }
  };

  const clearUserData = () => {
    setDocuments([]);
    setSelectedDocId(null);
    setQuizzes([]);
    setResults([]);
    setSettings(null);
  };

  useEffect(() => {
    const handleUnauthorized = () => {
      clearUserData();
      setCurrentUser(null);
    };
    const handleRenewed = (event) => {
      clearUserData();
      setCurrentUser(event.detail);
      setInfoBanner('Sunucu yeniden başladı, yeni oturum açıldı. Bu cihazda saklanan kitaplar ve anahtarlar geri yükleniyor.');
      setTimeout(() => setInfoBanner(''), 12000);
    };
    const handleHash = () => setShowLogin(window.location.hash === '#giris');
    window.addEventListener('auth:unauthorized', handleUnauthorized);
    window.addEventListener('auth:renewed', handleRenewed);
    window.addEventListener('hashchange', handleHash);
    openSession();
    return () => {
      window.removeEventListener('auth:unauthorized', handleUnauthorized);
      window.removeEventListener('auth:renewed', handleRenewed);
      window.removeEventListener('hashchange', handleHash);
    };
  }, []);

  // Ücretsiz sunucu 15 dakika istek almayınca uyur. Sınav yazılırken uyumasın; unutulan sekme onu açık tutmasın.
  useEffect(() => {
    let lastActive = Date.now();
    const touch = () => { lastActive = Date.now(); };
    const events = ['pointerdown', 'keydown'];
    events.forEach((name) => window.addEventListener(name, touch, { passive: true }));
    const timer = setInterval(() => {
      if (Date.now() - lastActive < 45 * 60000) fetch('/api/health').catch(() => {});
    }, 9 * 60000);
    return () => {
      clearInterval(timer);
      events.forEach((name) => window.removeEventListener(name, touch));
    };
  }, []);

  // İlk veri yükleme (yalnızca oturum açıldığında)
  useEffect(() => {
    if (!currentUser) return;
    fetchDocuments();
    fetchQuizzes();
    fetchResults();
    fetchSettings();
  }, [currentUser?.id]);

  const fetchDocuments = async () => {
    const requestToken = getAuthToken();
    const isCurrent = () => requestToken === getAuthToken();
    try {
      const res = await apiFetch('/api/documents');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const docs = (await res.json()).documents || [];
      if (!isCurrent()) return;
      setDocuments(docs);
      const previousId = lastDocIdRef.current;
      setSelectedDocId((current) => current || (docs.find((d) => d.id === previousId) || docs[0])?.id || null);
      if (usesDeviceBooks(getAuthUser())) await syncBooks(docs, previousId, isCurrent);
    } catch (err) {
      console.error('Belgeler yüklenemedi:', err);
    }
  };

  const syncBooks = async (docs, previousId, isCurrent) => {
    let failed = 0;
    try {
      failed = await syncDeviceBooks(docs.map((d) => d.id), {
        onProgress: (index, total) => isCurrent() && setBookSync({ index, total }),
        onRestored: (doc, oldId) => {
          if (!isCurrent()) return;
          setDocuments((prev) => [...prev.filter((d) => d.id !== doc.id), doc]);
          setSelectedDocId((current) => (!current || oldId === previousId ? doc.id : current));
        },
      });
    } finally {
      if (isCurrent()) setBookSync(null);
    }
    if (failed && isCurrent()) {
      setErrorMessage(`${failed} kitap geri yüklenemedi. Kitaplar cihazınızda duruyor, sayfayı yenileyince tekrar denenir.`);
    }
  };

  const fetchQuizzes = async () => {
    const requestToken = getAuthToken();
    try {
      const res = await apiFetch('/api/quizzes');
      const data = await res.json();
      if (requestToken === getAuthToken() && data.quizzes) {
        setQuizzes(data.quizzes);
        saveRecordsOnDevice();
      }
    } catch (err) {
      console.error('Testler yüklenemedi:', err);
    }
  };

  const fetchResults = async () => {
    const requestToken = getAuthToken();
    try {
      const res = await apiFetch('/api/results');
      const data = await res.json();
      if (requestToken === getAuthToken() && data.results) {
        setResults(data.results);
        saveRecordsOnDevice();
      }
    } catch (err) {
      console.error('Sonuçlar yüklenemedi:', err);
    }
  };

  const fetchSettings = async () => {
    const requestToken = getAuthToken();
    try {
      let res = await apiFetch('/api/settings');
      let data = await res.json();
      if (requestToken === getAuthToken() && await restoreDeviceKeys(getAuthUser(), data.provider_keys)) {
        res = await apiFetch('/api/settings');
        data = await res.json();
      }
      if (requestToken !== getAuthToken()) return;
      setSettings(data);
      if (data.default_difficulty) setDifficulty(data.default_difficulty);
      if (data.default_question_count) setQuestionCount(data.default_question_count);
    } catch (err) {
      console.error('Ayarlar yüklenemedi:', err);
    }
  };

  const handleUploadSuccess = async (newDoc) => {
    setDocuments((prev) => {
      const filtered = prev.filter((d) => d.id !== newDoc.id);
      return [newDoc, ...filtered];
    });
    setSelectedDocId(newDoc.id);
    setSelectedTopicIds([]);
    setCustomTopic('');
    setInfoBanner(`"${newDoc.filename}" yüklendi ve ${newDoc.topics.length} konu çıkarıldı!`);
    setTimeout(() => setInfoBanner(''), 6000);
    if (!usesDeviceBooks(getAuthUser())) return;
    try {
      await saveDeviceBook(newDoc.id);
    } catch (err) {
      console.error('Kitap cihaza kaydedilemedi:', err);
      setErrorMessage(`"${newDoc.filename}" bu cihaza kaydedilemedi. Şimdi kullanabilirsiniz, ama sunucu yeniden başlarsa tekrar yüklemeniz gerekir.`);
    }
  };

  const handleDeleteDoc = async (docId) => {
    if (!window.confirm(tx('Bu belgeyi silmek istediğinize emin misiniz?'))) return;
    try {
      const response = await apiFetch(`/api/documents/${docId}`, { method: 'DELETE' });
      if (!response.ok) throw new Error('Document deletion failed');
      if (usesDeviceBooks(getAuthUser())) await deleteDeviceBook(docId).catch(() => {});
      setDocuments((prev) => prev.filter((d) => d.id !== docId));
      if (selectedDocId === docId) {
        setSelectedDocId(documents.find((d) => d.id !== docId)?.id || null);
        setSelectedTopicIds([]);
      }
    } catch (err) {
      console.error('Belge silinemedi:', err);
      setErrorMessage('Silinemedi. Tekrar deneyin.');
    }
  };

  const handleToggleTopic = (topicId) => {
    setSelectedTopicIds((prev) =>
      prev.includes(topicId) ? prev.filter((id) => id !== topicId) : [...prev, topicId]
    );
  };

  const handleSelectAllTopics = () => {
    const currentDoc = documents.find((d) => d.id === selectedDocId);
    if (currentDoc && currentDoc.topics) {
      setSelectedTopicIds(currentDoc.topics.map((t) => t.id));
    }
  };

  const handleClearAllTopics = () => {
    setSelectedTopicIds([]);
  };

  const handleGenerateQuiz = async () => {
    if (!selectedDocId) {
      setErrorMessage(lang === 'de' ? 'Bitte wählen Sie zuerst ein PDF-Dokument aus.' : 'Lütfen önce bir PDF dosyası seçin veya yükleyin.');
      return;
    }
    if (selectedTopicIds.length === 0 && !customTopic.trim()) {
      setErrorMessage(lang === 'de' ? 'Bitte wählen Sie mindestens ein Thema aus.' : 'Lütfen test üretmek için en az bir konu başlığı seçin.');
      return;
    }

    setErrorMessage('');
    setIsGenerating(true);

    try {
      const res = await apiFetch('/api/generate-quiz', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          doc_id: selectedDocId,
          topic_ids: selectedTopicIds,
          custom_topic_name: customTopic.trim() || undefined,
          question_count: questionCount,
          difficulty: difficulty,
          question_style: questionStyle,
          question_type: questionType,
          language: lang,
          ...sharedAiPayload(currentUser, settings?.provider_keys)
        })
      });

      const data = await res.json();
      if (!res.ok) {
        throw new Error(errorDetail(data, 'Test üretimi sırasında bir hata oluştu.'));
      }

      if (data.quiz) {
        startQuiz(data.quiz);
        fetchQuizzes();
      }
    } catch (err) {
      setErrorMessage(err.message || 'Soru oluşturulamadı.');
    } finally {
      setIsGenerating(false);
    }
  };

  // Yarım test bırakılmak istenmezse yeni üretilen test yine Kayıtlı Testler'de durur.
  const startQuiz = (quiz) => {
    if (quizRun && currentQuiz?.id === quiz.id) {
      setActiveTab('player');
      return;
    }
    if (quizRun && !window.confirm(tx('Yarım kalan testinizdeki cevaplar silinecek. Yeni testi başlatmak istiyor musunuz?'))) return;
    clearDrafts('test:');
    setCurrentQuiz(quiz);
    setQuizRun(Date.now());
    setActiveTab('player');
  };

  const endQuiz = () => {
    setQuizRun(0);
    clearDrafts('test:');
  };

  const handleSubmitQuiz = async (submission) => {
    try {
      const res = await apiFetch('/api/submit-quiz', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(submission)
      });

      const data = await res.json();
      if (!res.ok || !data.result) throw new Error(errorDetail(data, 'Değerlendirme yapılamadı.'));
      setErrorMessage('');
      setCurrentResult(data.result);
      setActiveTab('result');
      endQuiz();
      fetchResults();
    } catch (err) {
      setErrorMessage(err instanceof TypeError ? 'Sunucuya ulaşılamadı. Sunucu uyanıyor olabilir.' : err.message);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  const handleDeleteQuiz = async (quizId) => {
    if (!window.confirm(tx('Bu test ve sonuçları silinecek. Emin misiniz?'))) return;
    try {
      const res = await apiFetch(`/api/quizzes/${quizId}`, { method: 'DELETE' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setQuizzes((prev) => prev.filter((q) => q.id !== quizId));
      if (quizRun && currentQuiz?.id === quizId) endQuiz();
      fetchResults();
    } catch (err) {
      console.error('Test silinemedi:', err);
      setErrorMessage('Silinemedi. Tekrar deneyin.');
    }
  };

  const handleSaveSettings = async (newSettings) => {
    try {
      await apiFetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newSettings)
      });
      fetchSettings();
    } catch (err) {
      console.error('Ayarlar kaydedilemedi:', err);
    }
  };

  const handleLogout = () => {
    clearAuthSession();
    clearUserData();
    endQuiz();
    clearDrafts();
    setCurrentUser(null);
    setActiveTab('kp');
    openSession();
  };

  if (!authChecked) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-300 flex items-center justify-center text-sm">
        {isWaking ? 'Sunucu uyanıyor, bu bir dakika kadar sürebilir.' : 'Yükleniyor...'}
      </div>
    );
  }

  if (authError) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-300 flex flex-col items-center justify-center gap-3 text-sm">
        <p>Sunucuya ulaşılamadı. Sunucu uyanıyor olabilir.</p>
        <button onClick={openSession} className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold">
          Tekrar dene
        </button>
      </div>
    );
  }

  if (showLogin || !currentUser) {
    return (
      <AuthScreen
        onAuthenticated={(user) => {
          clearUserData();
          setCurrentUser(user);
          window.history.replaceState(null, '', window.location.pathname);
          setShowLogin(false);
        }}
      />
    );
  }

  const hasAnyKey = Object.values(settings?.provider_keys || {}).some(Boolean);
  const activeDoc = documents.find((d) => d.id === selectedDocId);

  return (
    <div className="min-h-screen bg-linear-to-b from-slate-900 to-slate-950 to-[480px] text-slate-100 flex flex-col">
      
      {/* Üst Menü / Navbar */}
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        hasApiKey={hasAnyKey}
        onOpenSettings={() => setIsSettingsOpen(true)}
        lang={lang}
        setLang={changeLang}
        currentUser={currentUser}
        onLogout={handleLogout}
      />

      {/* Ana İçerik */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 pt-6 pb-28 xl:pb-6">
        
        {/* Bilgilendirme ve Hata Bildirimleri */}
        {isWaking && (
          <div role="status" className="mb-6 px-4 py-3 rounded-2xl bg-slate-900/80 border border-slate-800 text-slate-300 flex items-center gap-2 text-xs sm:text-sm">
            <Loader2 className="w-4 h-4 shrink-0 animate-spin text-teal-400" />
            <span>Sunucu uyanıyor, bu bir dakika kadar sürebilir.</span>
          </div>
        )}

        {bookSync && (
          <div role="status" className="mb-6 px-4 py-3 rounded-2xl bg-slate-900/80 border border-slate-800 text-slate-300 flex items-center gap-2 text-xs sm:text-sm">
            <Loader2 className="w-4 h-4 shrink-0 animate-spin text-teal-400" />
            <span>
              {lang === 'de' ? 'Bücher werden wiederhergestellt' : 'Kitaplarınız geri yükleniyor'} ({bookSync.index}/{bookSync.total})
            </span>
          </div>
        )}

        {infoBanner && (
          <div className="mb-6 p-4 rounded-2xl bg-teal-950/40 border border-teal-700/60 text-teal-300 flex items-center justify-between text-xs sm:text-sm animate-pulse-subtle">
            <div className="flex items-center space-x-2">
              <CheckCircle2 className="w-4 h-4 shrink-0 text-teal-400" />
              <span>{infoBanner}</span>
            </div>
          </div>
        )}

        {quizRun > 0 && activeTab !== 'player' && (
          <div className="mb-6 px-4 py-3 rounded-2xl bg-slate-900/80 border border-blue-800 text-slate-200 flex items-center justify-between gap-3 text-xs sm:text-sm">
            <span>Yarım kalan bir testiniz var.</span>
            <button type="button" onClick={() => setActiveTab('player')} className="shrink-0 px-3 py-1.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold">
              Teste dön
            </button>
          </div>
        )}

        {errorMessage && (
          <div className="mb-6 p-4 rounded-2xl bg-rose-950/40 border border-rose-800 text-rose-300 flex items-center justify-between text-xs sm:text-sm">
            <div className="flex items-center space-x-2">
              <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
              <span>{errorMessage}</span>
            </div>
            <button onClick={() => setErrorMessage('')} className="text-xs text-rose-400 underline">Kapat</button>
          </div>
        )}

        {/* 0. SEKME: RP STUTTGART ATA KENNTNISPRÜFUNG MERKEZİ */}
        {activeTab === 'admin' && currentUser?.role === 'admin' && <AdminPanel onLogout={handleLogout} />}
        {/* Sekme değişince yarım kalan sınav kaybolmasın diye gizlenir, kaldırılmaz. */}
        <div className={activeTab === 'kp' ? '' : 'hidden'}>
          <ErrorBoundary>
          <KenntnispruefungHub
            lang={lang}
            documents={documents}
            selectedDocId={selectedDocId}
            currentUser={currentUser}
            providerKeys={settings?.provider_keys}
            onSettingsChanged={fetchSettings}
            onOpenLibrary={() => setActiveTab('documents')}
          />
          </ErrorBoundary>
        </div>
        {quizRun > 0 && currentQuiz && (
          <div className={activeTab === 'player' ? '' : 'hidden'}>
            <ErrorBoundary>
              <QuizPlayer
                key={quizRun}
                quiz={currentQuiz}
                active={activeTab === 'player'}
                onSubmitQuiz={handleSubmitQuiz}
                onCancel={() => {
                  if (!window.confirm(tx('Testten çıkarsanız cevaplarınız silinir. Çıkmak istiyor musunuz?'))) return;
                  endQuiz();
                  setActiveTab('create');
                }}
              />
            </ErrorBoundary>
          </div>
        )}
        <ErrorBoundary key={activeTab}>


        {/* 2. SEKME: SORU HAZIRLA (KLASİK & ÇOKTAN SEÇMELİ) */}
        {activeTab === 'create' && (
          <div className="space-y-6">
            
            {/* Karşılama Banner'ı */}
            <div className="bg-gradient-to-r from-blue-900/40 via-indigo-900/20 to-teal-900/30 border border-slate-800/80 rounded-3xl p-6 sm:p-8 shadow-xl flex flex-col md:flex-row items-start md:items-center justify-between gap-6">
              <div className="space-y-2 max-w-2xl">
                <div className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-full bg-blue-500/10 border border-blue-500/20 text-blue-300 text-xs font-semibold">
                  <Sparkles className="w-3.5 h-3.5 text-blue-400" />
                  <span>{lang === 'de' ? 'Intelligente Fallfragen-Engine' : 'Yapay Zeka Destekli Soru Motoru'}</span>
                </div>
                <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
                  {lang === 'de' ? 'Klassische Fallfragen & Multiple-Choice aus PDFs' : 'PDF\'lerinizden Klasik Vaka Soruları & Test Hazırlayın'}
                </h1>
                <p className="text-sm text-slate-300 leading-relaxed">
                  {lang === 'de' 
                    ? 'Laden Sie Ihre Skripte oder Lehrbücher hoch. Wählen Sie ein Thema aus, um offene klinische Fallanalysen oder 5-fach Multiple-Choice-Fragen zu generieren.'
                    : 'Tıp kitaplarınızı ve ders notlarınızı yükleyin. Seçtiğiniz konudan ister açık uçlu klasik vaka soruları, ister 5 şıklı test üretin.'}
                </p>
              </div>

              {settings && !hasAnyKey && (
                <button
                  onClick={() => setIsSettingsOpen(true)}
                  className="px-4 py-2.5 rounded-2xl bg-amber-500/10 border border-amber-500/30 text-amber-300 hover:bg-amber-500/20 text-xs font-semibold flex items-center space-x-2 shrink-0 transition-all"
                >
                  <span>Gemini API Key Tanımla</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              )}
            </div>

            {/* Çalışma Alanı */}
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              
              {/* Sol Sütun: PDF Seçimi ve Konu Listesi */}
              <div className="lg:col-span-7 space-y-6">
                
                {/* PDF Seçimi & Yükleme */}
                <div className="bg-slate-900/40 border border-slate-800 rounded-3xl p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-bold text-slate-200 flex items-center space-x-2">
                      <BookOpen className="w-4 h-4 text-blue-400" />
                      <span>{t.selectedDoc}</span>
                    </h3>
                    <button
                      onClick={() => setActiveTab('documents')}
                      className="text-xs text-blue-400 hover:underline"
                    >
                      {lang === 'de' ? 'Neues PDF Hochladen →' : 'Yeni PDF Yükle →'}
                    </button>
                  </div>

                  {documents.length === 0 ? (
                    <div className="p-6 text-center border border-dashed border-slate-700 rounded-2xl bg-slate-950/40">
                      <p className="text-xs text-slate-400 mb-3">
                        {lang === 'de' ? 'Keine PDF-Dokumente vorhanden.' : 'Henüz yüklü bir PDF belgesi bulunmuyor.'}
                      </p>
                      <button
                        onClick={() => setActiveTab('documents')}
                        className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold shadow-md"
                      >
                        {lang === 'de' ? 'PDF Hochladen' : 'Hemen PDF Yükle'}
                      </button>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      <select
                        value={selectedDocId || ''}
                        onChange={(e) => {
                          setSelectedDocId(e.target.value);
                          setSelectedTopicIds([]);
                        }}
                        className="w-full bg-slate-950 border border-slate-700 rounded-xl px-4 py-3 text-xs text-slate-100 font-medium focus:outline-none focus:border-blue-500"
                      >
                        {documents.map((doc) => (
                          <option key={doc.id} value={doc.id}>
                            📄 {doc.filename} ({doc.page_count} {lang === 'de' ? 'Seiten' : 'Sayfa'} - {doc.topics?.length || 0} {lang === 'de' ? 'Themen' : 'Konu'})
                          </option>
                        ))}
                      </select>
                    </div>
                  )}
                </div>

                {/* Konu Başlığı Seçici */}
                {activeDoc && (
                  <TopicSelector
                    topics={activeDoc.topics}
                    selectedTopicIds={selectedTopicIds}
                    onToggleTopic={handleToggleTopic}
                    onSelectAll={handleSelectAllTopics}
                    onClearAll={handleClearAllTopics}
                    customTopic={customTopic}
                    onCustomTopicChange={setCustomTopic}
                  />
                )}

              </div>

              {/* Sağ Sütun: Sınav Yapılandırması */}
              <div className="lg:col-span-5">
                <QuizConfig
                  questionCount={questionCount}
                  setQuestionCount={setQuestionCount}
                  difficulty={difficulty}
                  setDifficulty={setDifficulty}
                  questionStyle={questionStyle}
                  setQuestionStyle={setQuestionStyle}
                  questionType={questionType}
                  setQuestionType={setQuestionType}
                  onGenerateQuiz={handleGenerateQuiz}
                  isGenerating={isGenerating}
                  disabled={!selectedDocId || (selectedTopicIds.length === 0 && !customTopic.trim())}
                  lang={lang}
                />
              </div>

            </div>

          </div>
        )}

        {/* 3. SEKME: AI SOHBET & ÖZET ASİSTANI */}
        {activeTab === 'chat' && (
          <AiChat
            lang={lang}
            documents={documents}
            selectedDocId={selectedDocId}
            onSelectDoc={setSelectedDocId}
            aiPayload={sharedAiPayload(currentUser, settings?.provider_keys)}
          />
        )}

        {/* 4. SEKME: PDF KÜTÜPHANESİ */}
        {activeTab === 'documents' && (
          <div className="max-w-4xl mx-auto space-y-6">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div>
                <h2 className="text-xl font-bold text-slate-100">{t.tabDocuments}</h2>
                <p className="text-xs text-slate-400">
                  {lang === 'de' ? 'Verwalten Sie Ihre medizinischen Skripte und Lehrbücher.' : 'Ders notlarınızı, tıp kitaplarınızı ve makalelerinizi yönetin.'}
                </p>
              </div>
            </div>

            <PdfUploader
              documents={documents}
              selectedDocId={selectedDocId}
              onSelectDoc={(id) => {
                setSelectedDocId(id);
                setSelectedTopicIds([]);
                setActiveTab('create');
              }}
              onUploadSuccess={handleUploadSuccess}
              onDeleteDoc={handleDeleteDoc}
              keptOnDevice={usesDeviceBooks(currentUser)}
            />
          </div>
        )}

        {/* 5. SEKME: KAYITLI TESTLER */}
        {activeTab === 'quizzes' && (
          <div className="space-y-10">
          <SavedQuizzes
            quizzes={quizzes}
            onPlayQuiz={startQuiz}
            onDeleteQuiz={handleDeleteQuiz}
          />
          {results.length > 0 && (
            <HistoryResults
              results={results}
              onSelectResult={(res) => {
                setCurrentResult(res);
                setActiveTab('result');
                window.scrollTo({ top: 0 });
              }}
            />
          )}
          </div>
        )}

        {activeTab === 'doctors' && <DoctorArea lang={lang} />}

        {/* 8. EKRAN: SINAV SONUCU & KARNE */}
        {activeTab === 'result' && currentResult && (
          <QuizResult
            result={currentResult}
            onRetake={() => {
              const q = [...quizzes, currentQuiz].find((item) => item?.id === currentResult.quiz_id);
              if (!q) {
                setErrorMessage('Bu testin soruları artık kayıtlı değil. Yeni bir test oluşturun.');
                window.scrollTo({ top: 0, behavior: 'smooth' });
              } else {
                startQuiz(q);
              }
            }}
            onNewQuiz={() => setActiveTab('create')}
          />
        )}

        </ErrorBoundary>
      </main>

      {/* Ayarlar Modalı */}
      {/* Her açılışta kayıtlı ayarlarla kurulur; yoksa varsayılanlar kayıtlı model ve zorluğun üstüne yazılır. */}
      {isSettingsOpen && (
        <SettingsModal
          onClose={() => setIsSettingsOpen(false)}
          settings={settings}
          onSaveSettings={handleSaveSettings}
        />
      )}

    </div>
  );
}
