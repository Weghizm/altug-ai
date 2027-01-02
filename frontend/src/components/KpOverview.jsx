import { CheckCircle2, ChevronRight, Sparkles, Trash2 } from 'lucide-react';
import BescheidEditor from './BescheidEditor';

const CARD = 'rounded-2xl bg-slate-900/80 border border-slate-800 p-5';
const BAR_COLORS = ['bg-teal-400', 'bg-sky-400', 'bg-violet-400', 'bg-amber-400', 'bg-rose-400', 'bg-lime-400', 'bg-orange-400', 'bg-cyan-200'];

export default function KpOverview({
  isDe, kbs, allKbs, domains, progress, attempts, plan, onSavePlan, aiPayload, ensureKey, onOral, onPractical, onDeleteAttempt,
  editing, setEditing,
}) {
  const total = kbs.reduce((sum, kb) => sum + kb.hours, 0);
  const color = (id) => BAR_COLORS[(Number(id.slice(2)) - 1) % BAR_COLORS.length];
  const practicalHours = Object.fromEntries((plan?.practical || []).map((d) => [d.id, d.hours]));
  const stats = progress?.practical_stats || {};
  const passedDomains = domains.filter((d) => stats[d.id]?.passed_count > 0).length;

  const facts = [
    [isDe ? 'Mündlich bestanden' : 'Geçilen sözlü deneme', `${progress?.oral_passed_count || 0} / ${progress?.oral_count || 0}`],
    [isDe ? 'Praktische Bereiche (Ziel: 2)' : 'Geçilen pratik alan (hedef: 2)', `${passedDomains} / ${domains.length}`],
    [isDe ? 'Mündliche Prüfung' : 'Sözlü sınav süresi', isDe ? '45–60 Min.' : '45–60 dk'],
    [isDe ? 'Bestanden bis Note' : 'Geçme notu en az', '4,0'],
  ];

  return (
    <div className="space-y-5">
      <section id="exam-plan" className={`${CARD} space-y-5 scroll-mt-20`}>
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
          <div>
            <h2 className="text-lg font-bold text-white">{isDe ? 'Mein Prüfungsplan' : 'Sınav planım'}</h2>
            <p className="mt-1 text-xs text-slate-400 leading-relaxed">
              {plan?.areas.length
                ? (isDe ? `${total} Theoriestunden aus deinem Bescheid. Die Fragen richten sich danach.` : `Bescheid’ındaki ${total} saatlik teorik eksiğe göre. Sorular bu alanlardan gelir.`)
                : (isDe ? `Beispielplan mit ${total} Stunden. Trage die Stunden aus deinem Bescheid ein, damit die Fragen zu dir passen.` : `Bu ${total} saatlik örnek bir plan. Sorular sana uysun diye kendi Bescheid’ındaki saatleri ekle.`)}
            </p>
          </div>
          <div className="flex flex-wrap gap-2 shrink-0">
            <button type="button" onClick={() => setEditing(!editing)} aria-expanded={editing}
              className={`px-4 py-2.5 rounded-xl text-xs font-bold ${plan ? 'bg-slate-800 hover:bg-slate-700 text-slate-100' : 'border border-teal-500/50 bg-teal-500/10 hover:bg-teal-500/20 text-teal-200'}`}>
              {plan ? (isDe ? 'Stunden ändern' : 'Saatleri düzenle') : (isDe ? 'Bescheid hinzufügen' : 'Bescheid ekle')}
            </button>
            <button type="button" onClick={() => onOral('ALL')}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-500 text-white text-xs font-bold">
              <Sparkles className="w-4 h-4" />
              <span>{isDe ? 'Mündliche Prüfung starten' : 'Sözlü sınavı başlat'}</span>
            </button>
          </div>
        </div>

        <div className="flex h-2.5 gap-0.5 overflow-hidden rounded-full" aria-hidden="true">
          {kbs.map((kb) => <div key={kb.id} className={color(kb.id)} style={{ flexGrow: kb.hours }} />)}
        </div>

        {editing && (
          <BescheidEditor isDe={isDe} allKbs={allKbs} domains={domains} plan={plan} onSave={onSavePlan}
            onClose={() => setEditing(false)} aiPayload={aiPayload} ensureKey={ensureKey} />
        )}

        <dl className="grid grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-4 border-t border-slate-800 pt-4">
          {facts.map(([label, value]) => (
            <div key={label}>
              <dt className="text-[11px] text-slate-400">{label}</dt>
              <dd className="mt-0.5 text-lg font-bold text-slate-100">{/^[\d ,/]+$/.test(value) ? <bdi dir="ltr">{value}</bdi> : value}</dd>
            </div>
          ))}
        </dl>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 items-start">
        <section className={CARD}>
          <h2 className="text-base font-bold text-white">{isDe ? 'Mündlicher Teil' : 'Sözlü bölüm'}</h2>
          <p className="text-xs text-slate-400 mt-0.5 mb-2">{isDe ? 'Bereich wählen, dazu kommen dann die meisten Fragen' : 'Bir alan seç, soruların çoğu ondan gelsin'}</p>
          <div className="divide-y divide-slate-800">
            {kbs.map((kb) => {
              const best = progress?.kb_stats?.[kb.id]?.best_grade;
              return (
                <button key={kb.id} type="button" onClick={() => onOral(kb.id)} className="group w-full flex items-center gap-3 py-3 text-start">
                  <span className={`w-1 self-stretch rounded-full shrink-0 ${color(kb.id)}`} />
                  <span className="flex-1 min-w-0">
                    <span className="block text-[11px] text-slate-400">
                      {isDe ? `${kb.id} · ${kb.hours} Std.` : `${kb.id} · ${kb.hours} saat`}
                    </span>
                    <span className="block text-sm font-semibold text-slate-200 leading-snug group-hover:text-white">{isDe ? kb.title_de : kb.title_tr}</span>
                  </span>
                  {best && (
                    <span className={`shrink-0 text-xs font-bold ${best <= 4 ? 'text-emerald-300' : 'text-rose-300'}`}>
                      {isDe ? `Note ${best}` : `Not ${best}`}
                    </span>
                  )}
                  <ChevronRight className="w-4 h-4 shrink-0 text-slate-500 group-hover:text-teal-300" />
                </button>
              );
            })}
          </div>
        </section>

        <section className={CARD}>
          <h2 className="text-base font-bold text-white">{isDe ? 'Praktischer Teil' : 'Pratik bölüm'}</h2>
          <p className="text-xs text-slate-400 mt-0.5 mb-2">
            {isDe ? '2 bis 4 Situationen, je höchstens 120 Min. Die Anzahl steht im Bescheid, jede muss einzeln bestanden werden.' : '2–4 durum, her biri en çok 120 dk. Sayısı Bescheid’da yazar, her durum ayrı ayrı geçilmeli.'}
          </p>
          <div className="divide-y divide-slate-800">
            {domains.map((d) => {
              const stat = stats[d.id];
              return (
                <button key={d.id} type="button" onClick={() => onPractical(d.id)} className="group w-full flex items-center gap-3 py-3 text-start">
                  <span className="flex-1 min-w-0">
                    {practicalHours[d.id] && (
                      <span className="block text-[11px] text-slate-400">
                        {isDe ? `${practicalHours[d.id]} Std. im Bescheid` : `Bescheid’da ${practicalHours[d.id]} saat`}
                      </span>
                    )}
                    <span className="block text-sm font-semibold text-slate-200 leading-snug group-hover:text-white">{isDe ? d.title_de : d.title_tr}</span>
                    <span className="block mt-0.5 text-[11px] text-slate-500 truncate" dir="ltr">{d.typical_ops.slice(0, 2).join(' · ')}</span>
                  </span>
                  {stat?.passed_count > 0 ? (
                    <span className="shrink-0 inline-flex items-center gap-1 text-xs font-bold text-emerald-300">
                      <CheckCircle2 className="w-3.5 h-3.5" /> {stat.best_grade}
                    </span>
                  ) : stat?.attempts > 0 && (
                    <span className="shrink-0 text-xs text-slate-400">{isDe ? `${stat.attempts} Versuche` : `${stat.attempts} deneme`}</span>
                  )}
                  <ChevronRight className="w-4 h-4 shrink-0 text-slate-500 group-hover:text-teal-300" />
                </button>
              );
            })}
          </div>
        </section>
      </div>

      {attempts.length > 0 && (
        <section className={CARD}>
          <h2 className="text-base font-bold text-white mb-1">{isDe ? 'Letzte Prüfungssimulationen' : 'Son Sınav Simülasyonları'}</h2>
          <div className="divide-y divide-slate-800">
            {attempts.slice(0, 8).map((a) => (
              <div key={a.id} className="flex items-center gap-3 py-2.5 text-xs">
                <span className="w-16 shrink-0 text-slate-400">
                  {a.mode === 'oral' ? (isDe ? 'Mündlich' : 'Sözlü') : (isDe ? 'Praktisch' : 'Pratik')}
                </span>
                <span className="flex-1 min-w-0 truncate font-semibold text-slate-200">{a.title}</span>
                <span className={`shrink-0 font-bold ${a.passed ? 'text-emerald-300' : 'text-rose-300'}`}>
                  {a.grade.toFixed(1)} · {a.passed ? (isDe ? 'Bestanden' : 'Geçti') : (isDe ? 'Nicht best.' : 'Kaldı')}
                </span>
                <button type="button" onClick={() => onDeleteAttempt(a.id)} title={isDe ? 'Löschen' : 'Sil'} aria-label={isDe ? 'Löschen' : 'Sil'}
                  className="shrink-0 p-1.5 text-slate-500 hover:text-rose-300">
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
