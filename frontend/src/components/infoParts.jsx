import { ExternalLink } from 'lucide-react';

// FSP ve ATA bilgi sayfalarının ortak parçaları.
export const CARD = 'rounded-2xl bg-slate-900 border border-slate-800 p-4 sm:p-5';
export const HEADING = 'text-sm font-bold text-slate-100';

export function SourceLinks({ sources, ids }) {
  return (
    <p className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[11px]">
      {ids.map((id) => (
        <a key={id} href={sources[id].url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-teal-300 hover:underline">
          {sources[id].label}<ExternalLink className="w-3 h-3" />
        </a>
      ))}
    </p>
  );
}

export function InfoSection({ section, sources, pick }) {
  const List = section.steps ? 'ol' : 'ul';
  return (
    <section className={CARD}>
      <h2 className={HEADING}>{pick(section.title)}</h2>
      <List className={`mt-3 space-y-2 ps-4 text-xs leading-relaxed text-slate-300 ${section.steps ? 'list-decimal' : 'list-disc'}`}>
        {section.items.map((item) => <li key={item[1]} className="break-words">{pick(item)}</li>)}
      </List>
      <SourceLinks sources={sources} ids={section.sources} />
    </section>
  );
}
