import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import type { Length, Tone } from '../types/news';

const PREFS_STORAGE_KEY = 'ct_reading_preferences_v1';

export interface PreferencesState {
  tone: Tone;
  length: Length;
}

interface PreferencesContextValue extends PreferencesState {
  setTone: (tone: Tone) => void;
  setLength: (length: Length) => void;
  setPreferences: (prefs: PreferencesState) => void;
}

const DEFAULT_PREFERENCES: PreferencesState = {
  tone: 'classic_editorial',
  length: 'standard',
};

const PreferencesContext = createContext<PreferencesContextValue | undefined>(undefined);

function readStoredPreferences(): PreferencesState {
  try {
    const raw = window.localStorage.getItem(PREFS_STORAGE_KEY);
    if (!raw) return DEFAULT_PREFERENCES;
    const parsed = JSON.parse(raw) as Partial<PreferencesState>;
    const validTones: Tone[] = ['classic_editorial', 'gen_z', 'executive_brief', 'eli5'];
    const validLengths: Length[] = ['quick', 'standard', 'deep_dive'];
    return {
      tone: parsed.tone && validTones.includes(parsed.tone) ? parsed.tone : DEFAULT_PREFERENCES.tone,
      length:
        parsed.length && validLengths.includes(parsed.length)
          ? parsed.length
          : DEFAULT_PREFERENCES.length,
    };
  } catch {
    return DEFAULT_PREFERENCES;
  }
}

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const [prefs, setPrefs] = useState<PreferencesState>(readStoredPreferences);

  useEffect(() => {
    try {
      window.localStorage.setItem(PREFS_STORAGE_KEY, JSON.stringify(prefs));
    } catch {
      // Ignore storage quota errors in restricted browsing contexts.
    }
  }, [prefs]);

  const setTone = (tone: Tone) => setPrefs((prev) => ({ ...prev, tone }));
  const setLength = (length: Length) => setPrefs((prev) => ({ ...prev, length }));

  return (
    <PreferencesContext.Provider
      value={{
        tone: prefs.tone,
        length: prefs.length,
        setTone,
        setLength,
        setPreferences: setPrefs,
      }}
    >
      {children}
    </PreferencesContext.Provider>
  );
}

export function usePreferences(): PreferencesContextValue {
  const ctx = useContext(PreferencesContext);
  if (!ctx) throw new Error('usePreferences must be used within PreferencesProvider');
  return ctx;
}
