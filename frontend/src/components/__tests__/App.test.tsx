import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { PreferencesProvider } from '../../context/PreferencesContext';
import { ThemeProvider } from '../../context/ThemeContext';
import { ChatPanel } from '../ChatPanel';
import { Header } from '../Header';
import { MarkdownContent } from '../MarkdownContent';
import { StoryCard } from '../StoryCard';
import type { ArticleSummaryItem } from '../../types/news';

const SAMPLE_ARTICLE: ArticleSummaryItem = {
  id: '1',
  slug: 'nvidia-ceo-jensen-huang-reinstatement-market-surge',
  category: 'Tech & AI',
  headline: 'NVIDIA Reinstates Jensen Huang',
  hook: 'Record surge follows board reversal.',
  published_at: '2026-11-24T09:30:00Z',
  byline: 'Silicon Valley Desk',
  starter_questions: ['What was the stock market impact?'],
};

function makeSseResponse(events: object[]) {
  const encoder = new TextEncoder();
  const bodyText = events.map((e) => `data: ${JSON.stringify(e)}\n\n`).join('');
  const stream = new ReadableStream({
    start(controller) {
      controller.enqueue(encoder.encode(bodyText));
      controller.close();
    },
  });
  return new Response(stream, {
    status: 200,
    headers: { 'Content-Type': 'text/event-stream' },
  });
}

describe('Conversational Times Frontend', () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.classList.remove('dark');
    vi.restoreAllMocks();
  });

  it('toggles Light/Dark theme and updates read-time badge on length change', () => {
    render(
      <ThemeProvider>
        <PreferencesProvider>
          <Header
            activeTab="Top Stories"
            onSelectTab={() => {}}
            onOpenAssistant={() => {}}
            onNavigateHome={() => {}}
            isArticleView={false}
          />
          <StoryCard article={SAMPLE_ARTICLE} onSelect={() => {}} />
        </PreferencesProvider>
      </ThemeProvider>,
    );

    expect(screen.getByText('3–5 min read')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Quick' }));
    expect(screen.getByText('1 min read')).toBeInTheDocument();
    expect(window.localStorage.getItem('ct_reading_preferences_v1')).toContain('quick');

    fireEvent.click(screen.getByRole('button', { name: /switch to dark mode/i }));
    expect(document.documentElement.classList.contains('dark')).toBe(true);
    expect(window.localStorage.getItem('ct_theme_mode_v1')).toBe('dark');
  });

  it('streams ChatPanel starter question and keeps Sources collapsed until toggled', async () => {
    const fetchMock = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      makeSseResponse([
        { type: 'token', content: 'Shares surged 31.5%.' },
        {
          type: 'sources',
          sources: [{ title: 'NVIDIA Investor News', url: 'https://nvidia.com/news' }],
        },
        { type: 'done' },
      ]),
    );

    render(
      <ChatPanel
        endpoint="/api/articles/nvidia-ceo-jensen-huang-reinstatement-market-surge/chat"
        starterQuestions={SAMPLE_ARTICLE.starter_questions}
        tone="classic_editorial"
      />,
    );

    fireEvent.click(screen.getByRole('button', { name: 'What was the stock market impact?' }));

    await waitFor(() => {
      expect(screen.getByText('Shares surged 31.5%.')).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);

    const sourcesToggle = screen.getByRole('button', { name: /Sources \(1\)/i });
    expect(sourcesToggle).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByRole('link', { name: /NVIDIA Investor News/i })).not.toBeInTheDocument();

    fireEvent.click(sourcesToggle);
    expect(sourcesToggle).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getByRole('link', { name: /NVIDIA Investor News/i })).toHaveAttribute(
      'href',
      'https://nvidia.com/news',
    );
  });

  it('renders Markdown headings, bold text, and bullet lists cleanly without raw symbols', () => {
    render(
      <MarkdownContent
        content={'### Executive Brief\n\n**NVDA** surged **31.5%**.\n\n- Key item one\n- Key item two'}
      />,
    );

    expect(screen.getByRole('heading', { name: 'Executive Brief' })).toBeInTheDocument();
    expect(screen.queryByText(/###/)).not.toBeInTheDocument();
    expect(screen.getByText('NVDA').tagName).toBe('STRONG');
    expect(screen.getByText('Key item one').closest('li')).toBeInTheDocument();
  });
});
