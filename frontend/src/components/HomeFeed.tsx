import { MessageSquare, Sparkles } from 'lucide-react';
import { usePreferences } from '../context/PreferencesContext';
import { TONE_OPTIONS, type ArticleSummaryItem, type NavTab } from '../types/news';
import { StoryCard } from './StoryCard';
import { Button, Card } from './ui/Primitives';

interface HomeFeedProps {
  articles: ArticleSummaryItem[];
  activeTab: NavTab;
  loading: boolean;
  error: string | null;
  onSelectArticle: (slug: string) => void;
  onOpenAssistant: () => void;
}

export function HomeFeed({
  articles,
  activeTab,
  loading,
  error,
  onSelectArticle,
  onOpenAssistant,
}: HomeFeedProps) {
  const { tone } = usePreferences();
  const activeToneLabel = TONE_OPTIONS.find((t) => t.value === tone)?.label ?? 'Classic Editorial';

  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2" aria-busy="true">
        {Array.from({ length: 4 }).map((_, idx) => (
          <Card key={idx} className="h-56 animate-pulse bg-surface-elevated p-6" />
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <Card className="border-danger/40 p-6">
        <p className="text-sm font-medium text-danger">{error}</p>
        <p className="mt-1 text-xs text-text-muted">
          Ensure the FastAPI backend is running on port 8000.
        </p>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {activeTab === 'For You' && (
        <Card className="flex flex-col justify-between gap-4 bg-surface-elevated p-6 sm:flex-row sm:items-center">
          <div>
            <div className="mb-1 flex items-center gap-2 font-mono text-xs uppercase tracking-wider text-text-muted">
              <Sparkles className="h-3.5 w-3.5" />
              <span>Personalized Daily Briefing · {activeToneLabel}</span>
            </div>
            <h1 className="text-xl font-semibold text-text">
              Want today&apos;s {articles.length} global stories in one live conversation?
            </h1>
            <p className="mt-1 text-sm text-text-muted">
              Launch the News Assistant for a synthesized briefing in your chosen voice, or pick any
              story below to read and interrogate it directly.
            </p>
          </div>
          <Button variant="primary" onClick={onOpenAssistant} className="shrink-0">
            <MessageSquare className="h-4 w-4" />
            <span>Start Conversational Briefing</span>
          </Button>
        </Card>
      )}

      {articles.length === 0 ? (
        <Card className="p-8 text-center">
          <p className="text-base font-medium text-text">No stories in this section right now.</p>
        </Card>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          {articles.map((article, idx) => (
            <StoryCard
              key={article.slug}
              article={article}
              featured={idx === 0 && (activeTab === 'Top Stories' || activeTab === 'For You')}
              onSelect={onSelectArticle}
            />
          ))}
        </div>
      )}
    </div>
  );
}
