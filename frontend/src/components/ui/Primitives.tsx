import type { ButtonHTMLAttributes, HTMLAttributes, ReactNode, Ref } from 'react';

export function Button({
  variant = 'outline',
  size = 'md',
  className = '',
  children,
  ref,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'outline' | 'ghost';
  size?: 'sm' | 'md';
  ref?: Ref<HTMLButtonElement>;
  children: ReactNode;
}) {
  const base =
    'inline-flex items-center justify-center gap-2 rounded-[4px] font-medium transition-colors cursor-pointer ' +
    'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-surface ' +
    'disabled:pointer-events-none disabled:opacity-50';

  const variants = {
    primary: 'bg-primary text-primary-foreground hover:opacity-90 border border-primary',
    outline: 'border border-border bg-surface text-text hover:bg-surface-elevated',
    ghost: 'border border-transparent bg-transparent text-text hover:bg-surface-elevated',
  };

  const sizes = {
    sm: 'px-3 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
  };

  return (
    <button
      ref={ref}
      type={props.type ?? 'button'}
      className={`${base} ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

export function Badge({
  tone = 'neutral',
  className = '',
  children,
}: {
  tone?: 'neutral' | 'solid' | 'success' | 'warning';
  className?: string;
  children: ReactNode;
}) {
  const tones = {
    neutral: 'border-border bg-surface-elevated text-text-muted',
    solid: 'border-primary bg-primary text-primary-foreground',
    success: 'border-success/30 bg-success/10 text-success',
    warning: 'border-warning/30 bg-warning/10 text-warning',
  };

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-[4px] border px-2 py-0.5 font-mono text-[12px] font-medium uppercase tracking-wider ${tones[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function Card({
  className = '',
  children,
  ...props
}: HTMLAttributes<HTMLDivElement> & { children?: ReactNode }) {
  return (
    <div
      className={`rounded-[8px] border border-border bg-surface text-text transition-colors ${className}`}
      {...props}
    >
      {children}
    </div>
  );
}
