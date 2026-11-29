import { useEffect, useMemo, useState } from 'react';
import { ArticleView } from './components/ArticleView';
import { Header } from './components/Header';
import { HomeFeed } from './components/HomeFeed';
import { NewsAssistantDrawer } from './components/NewsAssistantDrawer';
import { Badge } from './components/ui/Primitives';
import { PreferencesProvider } from './context/PreferencesContext';
import { ThemeProvider } from './context/ThemeContext';
import { fetchArticles, fetchHealth } from './lib/api';
import type { ArticleSummaryItem, HealthStatus, NavTab } from './types/news';

function NewsAppShell() {
  const [articles, setArticles] = useState<ArticleSummaryItem[]>([]);
  const [activeTab, setActiveTab] = useState<NavTab>('Top Stories');
  const [selectedSlug, setSelectedSlug] = useState<string | null>(null);
  const [assistantOpen, setAssistantOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);

  useEffect(() => {
    fetchArticles()
      .then(setArticles)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));

    fetchHealth()
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  const filteredArticles = useMemo(() => {
    if (activeTab === 'Top Stories' || activeTab === 'For You') {
      return articles;
    }
    return articles.filter((a) => a.category === activeTab);
  }, [articles, activeTab]);

  return (
    <div className="min-h-screen bg-surface text-text">
      <Header
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onOpenAssistant={() => setAssistantOpen(true)}
        onNavigateHome={() => setSelectedSlug(null)}
        isArticleView={selectedSlug !== null}
      />

      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        {health && !health.gemini_configured && (
          <div className="mb-6 flex items-center justify-between rounded-[4px] border border-warning/40 bg-warning/10 px-4 py-2 text-xs text-warning">
            <span>
              <code>GEMINI_API_KEY</code> is not configured in <code>backend/.env</code>. Pre-cached
              stories work, while live adaptation and Q&amp;A require your Gemini key.
            </span>
            <Badge tone="warning">Demo Cache Mode</Badge>
          </div>
        )}

        {selectedSlug ? (
          <ArticleView slug={selectedSlug} onBack={() => setSelectedSlug(null)} />
        ) : (
          <HomeFeed
            articles={filteredArticles}
            activeTab={activeTab}
            loading={loading}
            error={error}
            onSelectArticle={setSelectedSlug}
            onOpenAssistant={() => setAssistantOpen(true)}
          />
        )}
      </main>

      <NewsAssistantDrawer
        open={assistantOpen}
        onClose={() => setAssistantOpen(false)}
        articles={articles}
      />
    </div>
  );
}

export default function App() {
  return (
    <ThemeProvider>
      <PreferencesProvider>
        <NewsAppShell />
      </PreferencesProvider>
    </ThemeProvider>
  );
}
