import React from 'react';
import { BookOpen, FileText, Settings, Sparkles, MessageSquare, Stethoscope, Globe, Award, LogOut, User, ShieldCheck, BriefcaseMedical } from 'lucide-react';
import { translations } from '../i18n';
import { LANGUAGES } from '../i18nRuntime';

export default function Navbar({ activeTab, setActiveTab, hasApiKey, onOpenSettings, lang = 'tr', setLang, currentUser, onLogout }) {
  const t = translations[lang] || translations.tr;

  const navItems = [
    { id: 'kp', label: lang === 'de' ? 'Prüfungen' : 'Sınavlar', icon: Award },
    { id: 'create', label: t.tabCreate, short: lang === 'de' ? 'Fragen' : 'Sorular', icon: Sparkles },
    { id: 'chat', label: t.tabChat, short: lang === 'de' ? 'Chat' : 'Sohbet', icon: MessageSquare },
    { id: 'documents', label: t.tabDocuments, short: lang === 'de' ? 'Bücher' : 'Kitaplar', icon: BookOpen },
    { id: 'quizzes', label: t.tabQuizzes, short: lang === 'de' ? 'Tests' : 'Testler', icon: FileText },
    { id: 'doctors', label: lang === 'de' ? 'Für Ärzte' : 'Doktorlar için', short: lang === 'de' ? 'Ärzte' : 'Doktor', icon: BriefcaseMedical },
    ...(currentUser?.role === 'admin' ? [{ id: 'admin', label: 'Admin', icon: ShieldCheck }] : []),
  ];

  return (
    <>
      {/* Üst Header (Masaüstü ve Mobil) */}
      <header className="no-print border-b border-slate-800 bg-slate-900/90 backdrop-blur-md sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-3 sm:px-6 lg:px-8 h-14 sm:h-16 flex items-center justify-between">
          
          {/* Logo */}
          <div className="flex items-center space-x-2.5 cursor-pointer" onClick={() => setActiveTab('kp')}>
            <div className="w-9 h-9 sm:w-10 sm:h-10 rounded-xl bg-teal-600 flex items-center justify-center">
              <Stethoscope className="w-5 h-5 text-white" />
            </div>
            <div>
              <span className="font-bold text-sm min-[380px]:text-base sm:text-lg text-white whitespace-nowrap">
                Sınav Asistanı
              </span>
            </div>
          </div>

          {/* Masaüstü Navigasyon */}
          <nav className="hidden xl:flex items-center space-x-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`flex items-center space-x-1.5 px-2.5 py-2 rounded-xl text-xs whitespace-nowrap font-semibold transition-all ${
                    isActive
                      ? 'bg-teal-500/15 text-teal-200'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                  }`}
                >
                  <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-teal-300' : 'text-slate-400'}`} />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>

          {/* Sağ Kontroller: Dil + Ayarlar */}
          <div className="flex items-center space-x-2">
            
            {/* Dil Değiştirici */}
            <label className="flex items-center gap-1.5 bg-slate-950 border border-slate-800 hover:border-slate-600 ps-2.5 pe-1 py-1 rounded-xl transition-colors">
              <Globe className="w-3.5 h-3.5 shrink-0 text-teal-400" />
              <select
                value={lang}
                onChange={(e) => setLang(e.target.value)}
                aria-label={lang === 'de' ? 'Sprache' : 'Dil'}
                className="bg-slate-950 text-slate-200 text-xs font-semibold py-0.5 focus:outline-none cursor-pointer"
              >
                {LANGUAGES.map((l) => (
                  <option key={l.id} value={l.id} lang={l.id} translate="no">{l.name}</option>
                ))}
              </select>
            </label>

            {/* Ayarlar Butonu */}
            <button
              onClick={onOpenSettings}
              className={`flex items-center space-x-1 px-2.5 py-1.5 rounded-xl text-xs font-medium border transition-colors ${
                hasApiKey
                  ? 'bg-emerald-950/40 border-emerald-700/50 text-emerald-400 hover:bg-emerald-900/50'
                  : 'bg-amber-950/40 border-amber-700/50 text-amber-300 hover:bg-amber-900/50'
              }`}
            >
              <div className={`w-2 h-2 rounded-full ${hasApiKey ? 'bg-emerald-400 ring-2 ring-emerald-400/30' : 'bg-amber-400 ring-2 ring-amber-400/30'}`} />
              <Settings className="w-3.5 h-3.5 text-slate-400" />
            </button>

            {currentUser && currentUser.role !== 'guest' && (
              <div className="flex items-center space-x-1.5 ps-1">
                <span className="hidden lg:inline-flex items-center space-x-1 px-2.5 py-1.5 rounded-xl bg-slate-800/80 border border-slate-700 text-xs text-slate-300">
                  <User className="w-3.5 h-3.5 text-indigo-400" />
                  <span>{currentUser.username}</span>
                </span>
                <button
                  onClick={onLogout}
                  title={lang === 'de' ? 'Abmelden' : 'Çıkış Yap'}
                  className="p-1.5 rounded-xl bg-slate-800/70 border border-slate-700 hover:bg-rose-950/50 hover:border-rose-700/60 text-slate-300 hover:text-rose-300 transition-colors"
                >
                  <LogOut className="w-3.5 h-3.5" />
                </button>
              </div>
            )}
          </div>

        </div>
      </header>

      {/* MOBİL ALT NAVİGASYON BARI (Telefonlarda başparmakla kolay geçiş) */}
      <div className="xl:hidden no-print fixed bottom-0 start-0 end-0 z-50 bg-slate-950/95 backdrop-blur-xl border-t border-slate-800 px-1 py-1.5 flex items-center">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`flex-1 min-w-0 flex flex-col items-center justify-center px-0.5 py-1.5 rounded-xl transition-all ${
                isActive
                  ? 'text-teal-400 font-bold scale-105'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Icon className="w-5 h-5 mb-0.5" />
              <span className="text-[10px] leading-tight truncate max-w-full">{item.short || item.label}</span>
            </button>
          );
        })}
      </div>
    </>
  );
}
