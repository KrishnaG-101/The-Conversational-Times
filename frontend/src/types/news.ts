export type Tone = 'classic_editorial' | 'gen_z' | 'executive_brief' | 'eli5';

export type Length = 'quick' | 'standard' | 'deep_dive';

export type Category = 'Tech & AI' | 'Markets' | 'World' | 'Politics';

export type NavTab = 'Top Stories' | 'For You' | Category;

export interface ArticleSummaryItem {
  id: string;
  slug: string;
  category: Category;
  headline: string;
  hook: string;
  published_at: string;
  byline: string;
  starter_questions: string[];
}

export interface ArticleDetail extends ArticleSummaryItem {
  cached_summaries: Record<string, string>;
}

export interface SummarizeResponse {
  slug: string;
  tone: Tone;
  length: Length;
  summary: string;
  cached: boolean;
  fallback: boolean;
}

export interface GroundingSource {
  title: string;
  url: string;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  sources?: GroundingSource[];
}

export interface HealthStatus {
  status: string;
  gemini_configured: boolean;
  model: string;
}

export const TONE_OPTIONS: { value: Tone; label: string; description: string }[] = [
  {
    value: 'classic_editorial',
    label: 'Classic Editorial',
    description: 'Authoritative NYT / Times prose',
  },
  {
    value: 'gen_z',
    label: 'Gen Z',
    description: 'Punchy, conversational, zero-fluff',
  },
  {
    value: 'executive_brief',
    label: 'Executive Brief',
    description: 'BLUF & market takeaways',
  },
  {
    value: 'eli5',
    label: 'ELI5',
    description: 'Plain English & analogies',
  },
];

export const LENGTH_OPTIONS: {
  value: Length;
  label: string;
  readTime: string;
  wordRange: string;
}[] = [
  {
    value: 'quick',
    label: 'Quick',
    readTime: '1 min read',
    wordRange: '120–240 words',
  },
  {
    value: 'standard',
    label: 'Standard',
    readTime: '3–5 min read',
    wordRange: '350–600 words',
  },
  {
    value: 'deep_dive',
    label: 'Deep Dive',
    readTime: '7–10 min read',
    wordRange: '700+ words',
  },
];
