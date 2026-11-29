import type {
  ArticleDetail,
  ArticleSummaryItem,
  ChatMessage,
  GroundingSource,
  HealthStatus,
  Length,
  SummarizeResponse,
  Tone,
} from '../types/news';

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '');

export async function fetchHealth(): Promise<HealthStatus> {
  const res = await fetch(`${API_BASE}/api/health`);
  if (!res.ok) throw new Error('Backend health check failed');
  return res.json() as Promise<HealthStatus>;
}

export async function fetchArticles(category?: string): Promise<ArticleSummaryItem[]> {
  const params = category ? `?category=${encodeURIComponent(category)}` : '';
  const res = await fetch(`${API_BASE}/api/articles${params}`);
  if (!res.ok) throw new Error('Failed to load stories');
  return res.json() as Promise<ArticleSummaryItem[]>;
}

export async function fetchArticleDetail(slug: string): Promise<ArticleDetail> {
  const res = await fetch(`${API_BASE}/api/articles/${encodeURIComponent(slug)}`);
  if (!res.ok) throw new Error('Story not found');
  return res.json() as Promise<ArticleDetail>;
}

export async function fetchTailoredSummary(
  slug: string,
  tone: Tone,
  length: Length,
): Promise<SummarizeResponse> {
  const res = await fetch(`${API_BASE}/api/articles/${encodeURIComponent(slug)}/summarize`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ tone, length }),
  });
  if (!res.ok) throw new Error('Failed to generate summary');
  return res.json() as Promise<SummarizeResponse>;
}

export interface StreamCallbacks {
  onToken: (token: string) => void;
  onSources: (sources: GroundingSource[]) => void;
  onDone: () => void;
  onError: (message: string) => void;
}

type SseEvent =
  | { type: 'token'; content: string }
  | { type: 'sources'; sources: GroundingSource[] }
  | { type: 'done' }
  | { type: 'error'; message: string };

export async function streamChat(
  endpoint: string,
  messages: ChatMessage[],
  tone: Tone,
  callbacks: StreamCallbacks,
  signal?: AbortSignal,
): Promise<void> {
  const payloadMessages = messages.map(({ role, content }) => ({ role, content }));
  const url = endpoint.startsWith('http') ? endpoint : `${API_BASE}${endpoint}`;
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ messages: payloadMessages, tone }),
    signal,
  });

  if (!res.ok || !res.body) {
    throw new Error(`Chat request failed (${res.status})`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  const dispatchFrame = (frame: string) => {
    const trimmed = frame.trim();
    if (!trimmed.startsWith('data:')) return;
    const rawJson = trimmed.slice(5).trim();
    if (!rawJson) return;
    const event = JSON.parse(rawJson) as SseEvent;
    if (event.type === 'token') callbacks.onToken(event.content);
    else if (event.type === 'sources') callbacks.onSources(event.sources);
    else if (event.type === 'done') callbacks.onDone();
    else if (event.type === 'error') callbacks.onError(event.message);
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const frames = buffer.split('\n\n');
    buffer = frames.pop() ?? '';
    for (const frame of frames) {
      dispatchFrame(frame);
    }
  }

  if (buffer.trim()) {
    dispatchFrame(buffer);
  }
}
