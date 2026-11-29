import { useEffect, useRef, useState } from 'react';
import { AlertTriangle, ArrowLeft, Clock, Sparkles } from 'lucide-react';
import { usePreferences } from '../context/PreferencesContext';
import { fetchArticleDetail, fetchTailoredSummary } from '../lib/api';
import {
  LENGTH_OPTIONS,
  TONE_OPTIONS,
  type ArticleDetail,
  type SummarizeResponse,
} from '../types/news';
import { ChatPanel } from './ChatPanel';
import { MarkdownContent } from './MarkdownContent';
import { Badge, Button, Card } from './ui/Primitives';

interface ArticleViewProps {
  slug: string;
  onBack: () => void;
}

export function ArticleView({ slug, onBack }: ArticleViewProps) {
  const { tone, length, setTone, setLength } = usePreferences();
  const [article, setArticle] = useState<ArticleDetail | null>(null);
  const [summaryData, setSummaryData] = useState<SummarizeResponse | null>(null);
  const [loadingArticle, setLoadingArticle] = useState(true);
  const [loadingSummary, setLoadingSummary] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const localCacheRef = useRef<Map<string, SummarizeResponse>>(new Map());

  useEffect(() => {
    let active = true;
    setLoadingArticle(true);
    setError(null);
    fetchArticleDetail(slug)
      .then((detail) => {
        if (!active) return;
        setArticle(detail);
        Object.entries(detail.cached_summaries).forEach(([key, text]) => {
          const [t, l] = key.split(':') as [typeof tone, typeof length];
          localCacheRef.current.set(`${detail.slug}:${t}:${l}`, {
            slug: detail.slug,
            tone: t,
            length: l,
            summary: text,
            cached: true,
            fallback: false,
          });
        });
      })
      .catch((err: Error) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoadingArticle(false);
      });
    return () => {
      active = false;
    };
  }, [slug]);

  useEffect(() => {
    if (!article) return;
    const cacheKey = `${article.slug}:${tone}:${length}`;
    const hit = localCacheRef.current.get(cacheKey);
    if (hit) {
      setSummaryData(hit);
      return;
    }

    let active = true;
    setLoadingSummary(true);
    fetchTailoredSummary(article.slug, tone, length)
      .then((res) => {
        if (!active) return;
        localCacheRef.current.set(cacheKey, res);
        setSummaryData(res);
      })
      .catch((err: Error) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoadingSummary(false);
      });
    return () => {
      active = false;
    };
  }, [article, tone, length]);

  if (loadingArticle) {
    return <Card className="h-96 animate-pulse bg-surface-elevated p-8" />;
  }

  if (error || !article) {
    return (
      <Card className="p-6">
        <p className="text-sm text-danger">{error ?? 'Article could not be loaded.'}</p>
        <Button variant="outline" size="sm" onClick={onBack} className="mt-4">
          <ArrowLeft className="h-4 w-4" />
          <span>Back to Front Page</span>
        </Button>
      </Card>
    );
  }

  const activeLengthMeta = LENGTH_OPTIONS.find((l) => l.value === length) ?? LENGTH_OPTIONS[1];
  const activeToneMeta = TONE_OPTIONS.find((t) => t.value === tone) ?? TONE_OPTIONS[0];

  return (
    <article className="mx-auto max-w-3xl space-y-8">
      <div>
        <Button variant="ghost" size="sm" onClick={onBack} className="mb-4 -ml-2">
          <ArrowLeft className="h-4 w-4" />
          <span>All Stories</span>
        </Button>

        <div className="mb-3 flex flex-wrap items-center gap-2">
          <Badge tone="solid">{article.category}</Badge>
          <span className="font-mono text-xs text-text-muted">{article.byline}</span>
          <span className="font-mono text-xs text-text-muted">·</span>
          <span className="inline-flex items-center gap-1 font-mono text-xs text-text-muted">
            <Clock className="h-3.5 w-3.5" />
            {activeLengthMeta.readTime}
          </span>
        </div>

        <h1 className="text-3xl font-bold tracking-tight text-text sm:text-[32px] leading-tight">
          {article.headline}
        </h1>
        <p className="mt-3 text-lg leading-relaxed text-text-muted">{article.hook}</p>
      </div>

      {/* Live Article-Level Tone × Length Switcher */}
      <Card className="bg-surface-elevated p-4">
        <div className="mb-2 flex items-center justify-between">
          <span className="inline-flex items-center gap-1.5 font-mono text-xs uppercase tracking-wider text-text-muted">
            <Sparkles className="h-3.5 w-3.5" />
            Live Reading Mode: {activeToneMeta.label} · {activeLengthMeta.label}
          </span>
          {summaryData?.cached && !summaryData.fallback && (
            <Badge tone="success">Instant Cache</Badge>
          )}
        </div>

        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap gap-1.5">
            {TONE_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                aria-pressed={tone === opt.value}
                onClick={() => setTone(opt.value)}
                className={`rounded-[4px] border px-2.5 py-1 text-xs font-medium cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                  tone === opt.value
                    ? 'border-primary bg-primary text-primary-foreground'
                    : 'border-border bg-surface text-text hover:bg-surface-elevated'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
          <div className="flex flex-wrap gap-1.5">
            {LENGTH_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                aria-pressed={length === opt.value}
                onClick={() => setLength(opt.value)}
                className={`rounded-[4px] border px-2.5 py-1 font-mono text-xs cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                  length === opt.value
                    ? 'border-primary bg-primary text-primary-foreground'
                    : 'border-border bg-surface text-text hover:bg-surface-elevated'
                }`}
              >
                {opt.label} ({opt.wordRange})
              </button>
            ))}
          </div>
        </div>
      </Card>

      {summaryData?.fallback && (
        <div
          role="status"
          className="flex items-center gap-2 rounded-[4px] border border-warning/40 bg-warning/10 px-4 py-2.5 text-xs text-warning"
        >
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>
            Live Gemini adaptation unavailable right now—showing our closest pre-cached edition.
          </span>
        </div>
      )}

      {/* Adaptive Editorial Body */}
      <section aria-label="Tailored news summary" className="border-b border-border pb-8">
        {loadingSummary ? (
          <div className="space-y-3" aria-busy="true">
            <p className="font-mono text-xs uppercase tracking-wider text-text-muted">
              Adapting story to {activeToneMeta.label} ({activeLengthMeta.label}) via Gemini...
            </p>
            <div className="h-4 w-full animate-pulse rounded bg-surface-elevated" />
            <div className="h-4 w-11/12 animate-pulse rounded bg-surface-elevated" />
            <div className="h-4 w-4/5 animate-pulse rounded bg-surface-elevated" />
          </div>
        ) : (
          <div>{summaryData ? <MarkdownContent content={summaryData.summary} variant="article" /> : null}</div>
        )}
      </section>

      {/* Inline Article-Scoped Conversational Q&A */}
      <section aria-label="Ask AI about this story" className="pt-2">
        <ChatPanel
          endpoint={`/api/articles/${article.slug}/chat`}
          starterQuestions={article.starter_questions}
          tone={tone}
          title="Ask About This Story"
          subtitle={`Answers adapt to your ${activeToneMeta.label} mode and use Google Search grounding for live follow-ups.`}
          placeholder="Ask about market impact, key timelines, or reactions..."
        />
      </section>
    </article>
  );
}
