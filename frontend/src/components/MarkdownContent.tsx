import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface MarkdownContentProps {
  content: string;
  variant?: 'article' | 'chat';
}

export function MarkdownContent({ content, variant = 'article' }: MarkdownContentProps) {
  const isChat = variant === 'chat';

  return (
    <div className={isChat ? 'text-sm leading-relaxed' : 'text-base leading-7'}>
      <Markdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ children }) => (
            <h2
              className={
                isChat
                  ? 'mt-3 mb-1.5 text-base font-semibold tracking-tight'
                  : 'mt-6 mb-3 text-2xl font-semibold tracking-tight text-text'
              }
            >
              {children}
            </h2>
          ),
          h2: ({ children }) => (
            <h2
              className={
                isChat
                  ? 'mt-3 mb-1.5 text-sm font-semibold tracking-tight'
                  : 'mt-6 mb-2.5 text-xl font-semibold tracking-tight text-text'
              }
            >
              {children}
            </h2>
          ),
          h3: ({ children }) => (
            <h3
              className={
                isChat
                  ? 'mt-2.5 mb-1 text-sm font-semibold'
                  : 'mt-5 mb-2 text-lg font-semibold text-text'
              }
            >
              {children}
            </h3>
          ),
          h4: ({ children }) => (
            <h4
              className={
                isChat
                  ? 'mt-2 mb-1 text-xs font-semibold uppercase tracking-wider text-text-muted'
                  : 'mt-4 mb-1.5 text-base font-semibold text-text'
              }
            >
              {children}
            </h4>
          ),
          p: ({ children }) => (
            <p className={isChat ? 'my-2 first:mt-0 last:mb-0' : 'my-4 first:mt-0 last:mb-0'}>
              {children}
            </p>
          ),
          ul: ({ children }) => (
            <ul className={isChat ? 'my-2 list-disc space-y-1 pl-5' : 'my-4 list-disc space-y-2 pl-6'}>
              {children}
            </ul>
          ),
          ol: ({ children }) => (
            <ol
              className={
                isChat ? 'my-2 list-decimal space-y-1 pl-5' : 'my-4 list-decimal space-y-2 pl-6'
              }
            >
              {children}
            </ol>
          ),
          li: ({ children }) => <li className="leading-relaxed">{children}</li>,
          strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
          em: ({ children }) => <em className="italic">{children}</em>,
          blockquote: ({ children }) => (
            <blockquote className="my-3 border-l-2 border-primary/50 pl-4 italic opacity-90">
              {children}
            </blockquote>
          ),
          hr: () => <hr className="my-6 border-border" />,
          code: ({ children }) => (
            <code className="rounded-[4px] border border-border bg-surface-elevated px-1.5 py-0.5 font-mono text-[0.85em]">
              {children}
            </code>
          ),
          a: ({ href, children }) => (
            <a
              href={href}
              target="_blank"
              rel="noopener noreferrer"
              className="underline decoration-border underline-offset-2 hover:decoration-primary"
            >
              {children}
            </a>
          ),
          table: ({ children }) => (
            <div className="my-4 overflow-x-auto">
              <table className="w-full border-collapse border border-border text-sm">
                {children}
              </table>
            </div>
          ),
          th: ({ children }) => (
            <th className="border border-border bg-surface-elevated px-3 py-2 text-left font-semibold">
              {children}
            </th>
          ),
          td: ({ children }) => (
            <td className="border border-border px-3 py-2">{children}</td>
          ),
        }}
      >
        {content}
      </Markdown>
    </div>
  );
}
