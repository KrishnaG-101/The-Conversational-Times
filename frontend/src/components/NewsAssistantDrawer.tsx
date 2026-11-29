import { useEffect, useRef } from 'react';
import { X } from 'lucide-react';
import { usePreferences } from '../context/PreferencesContext';
import { TONE_OPTIONS, type ArticleSummaryItem } from '../types/news';
import { ChatPanel } from './ChatPanel';
import { Button } from './ui/Primitives';

interface NewsAssistantDrawerProps {
  open: boolean;
  onClose: () => void;
  articles: ArticleSummaryItem[];
}

const ASSISTANT_STARTERS = [
  "Give me today's 60-second briefing across all stories",
  'How does the NVIDIA CEO saga tie into Washington and trade policy?',
  'Compare today’s Tech & AI and Markets stories',
  'What are the biggest global risks right now?',
];

export function NewsAssistantDrawer({ open, onClose, articles }: NewsAssistantDrawerProps) {
  const { tone } = usePreferences();
  const closeBtnRef = useRef<HTMLButtonElement | null>(null);
  const activeToneLabel = TONE_OPTIONS.find((t) => t.value === tone)?.label ?? 'Classic Editorial';

  useEffect(() => {
    if (!open) return;
    closeBtnRef.current?.focus();
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const topHeadlines = articles
    .slice(0, 3)
    .map((a) => `- **[${a.category}]** ${a.headline}`)
    .join('\n');

  const initialGreeting = `**Today's Briefing (${activeToneLabel} mode):**\n\nHere are the top headlines leading today's edition:\n\n${topHeadlines}\n\nAsk me to summarize any section, connect stories across beats, or check live updates via web & news grounding.`;

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      {/* Backdrop */}
      <div
        aria-hidden="true"
        onClick={onClose}
        className="fixed inset-0 bg-black/50 backdrop-blur-[1px]"
      />

      {/* Drawer Panel */}
      <aside
        role="dialog"
        aria-modal="true"
        aria-label="News Assistant"
        className="relative z-10 flex h-full w-full max-w-lg flex-col border-l border-border bg-surface shadow-2xl"
      >
        <div className="flex items-center justify-between border-b border-border px-6 py-4">
          <div>
            <h2 className="text-base font-semibold text-text">News Assistant &amp; Feeder</h2>
            <p className="font-mono text-[12px] uppercase tracking-wider text-text-muted">
              Voice: {activeToneLabel} · Live Search Grounded
            </p>
          </div>
          <Button
            ref={closeBtnRef}
            variant="ghost"
            size="sm"
            onClick={onClose}
            aria-label="Close News Assistant"
          >
            <X className="h-4 w-4" />
          </Button>
        </div>

        <div className="flex-1 overflow-y-auto p-6">
          <ChatPanel
            endpoint="/api/assistant/chat"
            starterQuestions={ASSISTANT_STARTERS}
            tone={tone}
            initialGreeting={initialGreeting}
            placeholder="Ask for a briefing, comparison, or live update..."
          />
        </div>
      </aside>
    </div>
  );
}
