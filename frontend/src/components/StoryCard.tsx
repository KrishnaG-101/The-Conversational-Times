import { ArrowRight, Clock } from 'lucide-react';
import { usePreferences } from '../context/PreferencesContext';
import { LENGTH_OPTIONS, type ArticleSummaryItem } from '../types/news';
import { Badge, Card } from './ui/Primitives';

interface StoryCardProps {
  article: ArticleSummaryItem;
  featured?: boolean;
  onSelect: (slug: string) => void;
}

function formatDate(iso: string): string {
  try {
    return new Intl.DateTimeFormat('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export function StoryCard({ article, featured = false, onSelect }: StoryCardProps) {
  const { length } = usePreferences();
  const activeLengthMeta =
    LENGTH_OPTIONS.find((opt) => opt.value === length) ?? LENGTH_OPTIONS[1];

  return (
    <Card
      className={`group flex flex-col justify-between p-6 hover:border-primary/60 ${
        featured ? 'lg:col-span-2 bg-surface-elevated/50' : ''
      }`}
    >
      <div>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Badge tone={featured ? 'solid' : 'neutral'}>{article.category}</Badge>
            <span className="font-mono text-[12px] text-text-muted">
              {formatDate(article.published_at)}
            </span>
          </div>
          <span className="inline-flex items-center gap-1 font-mono text-[12px] text-text-muted">
            <Clock className="h-3.5 w-3.5" />
            {activeLengthMeta.readTime}
          </span>
        </div>

        <h2
          className={`font-semibold tracking-tight text-text ${
            featured ? 'text-2xl sm:text-[28px] leading-tight' : 'text-xl leading-snug'
          }`}
        >
          <button
            type="button"
            onClick={() => onSelect(article.slug)}
            className="text-left hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-[4px] cursor-pointer"
          >
            {article.headline}
          </button>
        </h2>

        <p className="mt-3 text-base leading-relaxed text-text-muted">{article.hook}</p>
      </div>

      <div className="mt-6 flex items-center justify-between border-t border-border pt-4">
        <span className="font-mono text-[12px] uppercase tracking-wider text-text-muted">
          {article.byline}
        </span>

        <button
          type="button"
          onClick={() => onSelect(article.slug)}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-text group-hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-[4px] cursor-pointer"
        >
          <span>Read &amp; Ask AI</span>
          <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
        </button>
      </div>
    </Card>
  );
}
