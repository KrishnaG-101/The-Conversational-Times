import { useEffect, useRef, useState, type FormEvent } from 'react';
import { ChevronDown, ChevronUp, ExternalLink, Send, Sparkles } from 'lucide-react';
import { streamChat } from '../lib/api';
import type { ChatMessage, GroundingSource, Tone } from '../types/news';
import { MarkdownContent } from './MarkdownContent';
import { Button, Card } from './ui/Primitives';

interface ChatPanelProps {
  endpoint: string;
  starterQuestions: string[];
  tone: Tone;
  placeholder?: string;
  initialGreeting?: string;
  title?: string;
  subtitle?: string;
}

function CollapsibleSources({ sources }: { sources: GroundingSource[] }) {
  const [open, setOpen] = useState(false);
  if (sources.length === 0) return null;

  return (
    <div className="mt-3 border-t border-border pt-2">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen((prev) => !prev)}
        className="inline-flex items-center gap-1.5 font-mono text-[12px] text-text-muted hover:text-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-[4px] cursor-pointer"
      >
        {open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        <span>Sources ({sources.length})</span>
      </button>

      {open && (
        <ul className="mt-2 space-y-1.5 pl-1">
          {sources.map((src) => (
            <li key={src.url} className="text-xs">
              <a
                href={src.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-text underline decoration-border underline-offset-2 hover:decoration-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-[4px]"
              >
                <ExternalLink className="h-3 w-3 shrink-0 text-text-muted" />
                <span className="truncate max-w-xs sm:max-w-md">{src.title}</span>
              </a>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function ChatPanel({
  endpoint,
  starterQuestions,
  tone,
  placeholder = 'Ask a follow-up question...',
  initialGreeting,
  title,
  subtitle,
}: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>(() =>
    initialGreeting ? [{ role: 'assistant', content: initialGreeting }] : [],
  );
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    abortRef.current?.abort();
    setMessages(initialGreeting ? [{ role: 'assistant', content: initialGreeting }] : []);
    setError(null);
    setStreaming(false);
  }, [endpoint, initialGreeting]);

  useEffect(() => {
    return () => abortRef.current?.abort();
  }, []);

  const sendQuestion = async (questionText: string) => {
    const trimmed = questionText.trim();
    if (!trimmed || streaming) return;

    setError(null);
    const userMessage: ChatMessage = { role: 'user', content: trimmed };
    const conversationForApi = [...messages.filter((m) => m.content !== initialGreeting), userMessage];
    const assistantIndex = messages.length + 1;

    setMessages((prev) => [...prev, userMessage, { role: 'assistant', content: '' }]);
    setInput('');
    setStreaming(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await streamChat(
        endpoint,
        conversationForApi,
        tone,
        {
          onToken: (token) => {
            setMessages((prev) =>
              prev.map((msg, idx) =>
                idx === assistantIndex ? { ...msg, content: msg.content + token } : msg,
              ),
            );
          },
          onSources: (sources) => {
            setMessages((prev) =>
              prev.map((msg, idx) => (idx === assistantIndex ? { ...msg, sources } : msg)),
            );
          },
          onDone: () => setStreaming(false),
          onError: (errMsg) => {
            setError(errMsg);
            setStreaming(false);
          },
        },
        controller.signal,
      );
    } catch (err) {
      if ((err as Error).name !== 'AbortError') {
        setError((err as Error).message || 'Unable to reach Gemini chat service.');
        setMessages((prev) => prev.filter((_, idx) => idx !== assistantIndex));
      }
    } finally {
      setStreaming(false);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    void sendQuestion(input);
  };

  return (
    <div className="space-y-4">
      {(title || subtitle) && (
        <div>
          {title && <h3 className="text-lg font-semibold text-text">{title}</h3>}
          {subtitle && <p className="mt-0.5 text-sm text-text-muted">{subtitle}</p>}
        </div>
      )}

      {/* Starter Prompt Chips */}
      {starterQuestions.length > 0 && (
        <div className="flex flex-wrap gap-2" aria-label="Suggested questions">
          {starterQuestions.map((q) => (
            <button
              key={q}
              type="button"
              disabled={streaming}
              onClick={() => void sendQuestion(q)}
              className="inline-flex items-center gap-1.5 rounded-[4px] border border-border bg-surface-elevated px-3 py-1.5 text-left text-xs font-medium text-text transition-colors hover:border-primary cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary disabled:opacity-50"
            >
              <Sparkles className="h-3 w-3 shrink-0 text-text-muted" />
              <span>{q}</span>
            </button>
          ))}
        </div>
      )}

      {/* Message Thread */}
      {messages.length > 0 && (
        <div className="space-y-3" aria-live="polite">
          {messages.map((msg, idx) => (
            <Card
              key={idx}
              className={`p-4 ${
                msg.role === 'user'
                  ? 'ml-auto max-w-[85%] bg-primary text-primary-foreground border-primary'
                  : 'bg-surface-elevated text-text'
              }`}
            >
              <div className="mb-1 font-mono text-[11px] uppercase tracking-wider opacity-70">
                {msg.role === 'user' ? 'You' : 'Gemini News Desk'}
              </div>
              <div className="text-sm leading-relaxed">
                {msg.content ? (
                  <MarkdownContent content={msg.content} variant="chat" />
                ) : streaming && idx === messages.length - 1 ? (
                  'Thinking...'
                ) : null}
              </div>
              {msg.role === 'assistant' && msg.sources && (
                <CollapsibleSources sources={msg.sources} />
              )}
            </Card>
          ))}
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="rounded-[4px] border border-danger/40 bg-danger/10 px-3 py-2 text-xs text-danger"
        >
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="flex items-center gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={placeholder}
          disabled={streaming}
          aria-label={placeholder}
          className="flex-1 rounded-[4px] border border-border bg-surface px-3 py-2 text-sm text-text placeholder:text-text-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary disabled:opacity-50"
        />
        <Button type="submit" variant="primary" disabled={streaming || !input.trim()}>
          <Send className="h-4 w-4" />
          <span>{streaming ? 'Streaming...' : 'Ask'}</span>
        </Button>
      </form>
    </div>
  );
}
