import { useState } from 'react';
import { MessageSquare, Moon, SlidersHorizontal, Sun } from 'lucide-react';
import { usePreferences } from '../context/PreferencesContext';
import { useTheme } from '../context/ThemeContext';
import {
  LENGTH_OPTIONS,
  TONE_OPTIONS,
  type NavTab,
} from '../types/news';
import { Button } from './ui/Primitives';

const NAV_TABS: NavTab[] = [
  'Top Stories',
  'For You',
  'Tech & AI',
  'Markets',
  'World',
  'Politics',
];

interface HeaderProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  onOpenAssistant: () => void;
  onNavigateHome: () => void;
  isArticleView: boolean;
}

export function Header({
  activeTab,
  onSelectTab,
  onOpenAssistant,
  onNavigateHome,
  isArticleView,
}: HeaderProps) {
  const { theme, toggleTheme } = useTheme();
  const { tone, length, setTone, setLength } = usePreferences();
  const [showPersonalize, setShowPersonalize] = useState(false);

  const formattedDate = new Intl.DateTimeFormat('en-US', {
    weekday: 'long',
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  }).format(new Date());

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-surface/95 backdrop-blur-sm">
      {/* Masthead Row */}
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="flex items-center justify-between gap-4 border-b border-border py-4">
          <div className="hidden items-center gap-2 font-mono text-xs uppercase tracking-wider text-text-muted md:flex">
            <span>{formattedDate}</span>
          </div>

          <button
            type="button"
            onClick={onNavigateHome}
            className="text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary rounded-[4px] md:text-center"
          >
            <span className="block text-xl font-bold tracking-tight text-text sm:text-2xl">
              The Conversational Times
            </span>
            <span className="block font-mono text-[12px] uppercase tracking-widest text-text-muted">
              Adaptive Edition · Gemini Powered
            </span>
          </button>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={toggleTheme}
              aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
              title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              <span className="hidden sm:inline">{theme === 'dark' ? 'Light' : 'Dark'}</span>
            </Button>

            <Button variant="primary" size="sm" onClick={onOpenAssistant}>
              <MessageSquare className="h-4 w-4" />
              <span>Ask News Assistant</span>
            </Button>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav
          aria-label="News sections"
          role="tablist"
          className="flex items-center gap-1 overflow-x-auto border-b border-border py-2"
        >
          {NAV_TABS.map((tab) => {
            const selected = !isArticleView && activeTab === tab;
            return (
              <button
                key={tab}
                role="tab"
                type="button"
                aria-selected={selected}
                onClick={() => {
                  onSelectTab(tab);
                  if (isArticleView) onNavigateHome();
                }}
                className={`whitespace-nowrap rounded-[4px] px-3 py-1.5 text-sm font-medium transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                  selected
                    ? 'bg-primary text-primary-foreground'
                    : 'text-text-muted hover:bg-surface-elevated hover:text-text'
                }`}
              >
                {tab === 'For You' ? 'For You · Daily Briefing' : tab}
              </button>
            );
          })}
        </nav>

        {/* Global Reading Mode Bar */}
        <div className="relative flex flex-wrap items-center justify-between gap-3 py-3">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-xs uppercase tracking-wider text-text-muted mr-1">
              Tone:
            </span>
            {TONE_OPTIONS.map((opt) => {
              const active = tone === opt.value;
              return (
                <button
                  key={opt.value}
                  type="button"
                  aria-pressed={active}
                  onClick={() => setTone(opt.value)}
                  className={`rounded-[4px] border px-2.5 py-1 text-xs font-medium transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                    active
                      ? 'border-primary bg-primary text-primary-foreground'
                      : 'border-border bg-surface text-text hover:bg-surface-elevated'
                  }`}
                >
                  {opt.label}
                </button>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono text-xs uppercase tracking-wider text-text-muted mr-1">
              Length:
            </span>
            {LENGTH_OPTIONS.map((opt) => {
              const active = length === opt.value;
              return (
                <button
                  key={opt.value}
                  type="button"
                  aria-pressed={active}
                  onClick={() => setLength(opt.value)}
                  className={`rounded-[4px] border px-2.5 py-1 font-mono text-xs transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary ${
                    active
                      ? 'border-primary bg-primary text-primary-foreground'
                      : 'border-border bg-surface text-text hover:bg-surface-elevated'
                  }`}
                >
                  {opt.label}
                </button>
              );
            })}

            <Button
              variant="ghost"
              size="sm"
              aria-expanded={showPersonalize}
              onClick={() => setShowPersonalize((v) => !v)}
              className="ml-1"
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              <span className="text-xs">Personalize</span>
            </Button>
          </div>

          {showPersonalize && (
            <div
              role="dialog"
              aria-label="Reading mode details"
              className="absolute right-0 top-full z-40 mt-1 w-80 rounded-[8px] border border-border bg-surface p-4 shadow-lg"
            >
              <div className="mb-2 flex items-center justify-between">
                <span className="font-mono text-xs uppercase tracking-wider text-text-muted">
                  Reading Mode Guide
                </span>
                <button
                  type="button"
                  onClick={() => setShowPersonalize(false)}
                  className="text-xs text-text-muted hover:text-text cursor-pointer"
                >
                  Close
                </button>
              </div>
              <p className="mb-3 text-xs leading-relaxed text-text-muted">
                Every article summary, Article Q&amp;A response, and News Assistant briefing adapts
                live to your selected voice and depth. Preferences save automatically.
              </p>
              <div className="space-y-1.5 border-t border-border pt-2">
                {LENGTH_OPTIONS.map((l) => (
                  <div key={l.value} className="flex justify-between font-mono text-[12px]">
                    <span className="font-medium text-text">{l.label}</span>
                    <span className="text-text-muted">
                      {l.readTime} · {l.wordRange}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
