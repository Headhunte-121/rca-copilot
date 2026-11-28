import * as Popover from '@radix-ui/react-popover';
import { AlertTriangle, Check, FileText, Pencil, Sparkles, User, X } from 'lucide-react';
import type { ButtonHTMLAttributes, ReactNode } from 'react';
import type { Evidence, FieldMeta } from '../api/types';

export function cx(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(' ');
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'ghost' | 'danger' };

export function Button({ variant = 'secondary', className, ...props }: ButtonProps) {
  const styles = {
    primary: 'bg-indigo-700 text-white hover:bg-indigo-800 disabled:bg-slate-300 disabled:text-slate-600',
    secondary: 'bg-white text-slate-800 border border-slate-300 hover:bg-slate-50 disabled:text-slate-400',
    ghost: 'text-slate-700 hover:bg-slate-100 disabled:text-slate-400',
    danger: 'bg-white text-red-800 border border-red-300 hover:bg-red-50',
  }[variant];
  return (
    <button
      type="button"
      {...props}
      className={cx('inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors disabled:cursor-not-allowed', styles, className)}
    />
  );
}

export function Pill({ tone, children, title, className }: { tone: 'amber' | 'green' | 'indigo' | 'red' | 'slate'; children: ReactNode; title?: string; className?: string }) {
  const styles = {
    amber: 'bg-amber-100 text-amber-900 border-amber-300',
    green: 'bg-green-100 text-green-900 border-green-300',
    indigo: 'bg-indigo-100 text-indigo-900 border-indigo-300',
    red: 'bg-red-100 text-red-900 border-red-300',
    slate: 'bg-slate-100 text-slate-800 border-slate-300',
  }[tone];
  return (
    <span title={title} className={cx('inline-flex items-center gap-1 whitespace-nowrap rounded-full border px-2 py-0.5 text-[11px] font-semibold', styles, className)}>
      {children}
    </span>
  );
}

export function EvidencePopover({ evidence, children }: { evidence: Evidence[]; children: ReactNode }) {
  return (
    <Popover.Root>
      <Popover.Trigger asChild>{children}</Popover.Trigger>
      <Popover.Portal>
        <Popover.Content sideOffset={6} className="z-50 max-w-sm rounded-lg border border-slate-200 bg-white p-3 text-xs text-slate-800 shadow-lg">
          <ul className="space-y-2.5">
            {evidence.map((e, i) => (
              <li key={i}>
                {e.kind === 'USER_STATEMENT' ? (
                  <p className="flex items-center gap-1.5 font-medium">
                    <User size={13} aria-hidden /> Stated by user (not documentary evidence)
                  </p>
                ) : (
                  <>
                    <p className="font-semibold">
                      {e.document_name ?? 'Source'} · page {e.page ?? 1}
                    </p>
                    <p className="my-1 border-l-2 border-slate-300 pl-2 text-slate-700">{e.snippet}</p>
                    <p className="font-mono text-[10px] text-slate-600">
                      {e.chunk_id} · {e.method === 'OCR' ? 'OCR' : 'Text layer'}
                    </p>
                  </>
                )}
              </li>
            ))}
          </ul>
          <Popover.Arrow className="fill-white" />
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}

/**
 * Per-field micro-indicators: icon plus text, never color alone.
 * `quiet` keeps the form clean: exceptions always show, the routine "AI suggested" does not,
 * and the source link appears on hover or keyboard focus of the enclosing `group`.
 */
export function MetaIndicators({ meta, evidence, quiet }: { meta?: FieldMeta | null; evidence?: Evidence[]; quiet?: boolean }) {
  const sources = evidence ?? meta?.provenance ?? [];
  const status = meta?.status;
  return (
    <span className="inline-flex flex-wrap items-center gap-1.5 text-[11px] text-slate-600">
      {status === 'AI_SUGGESTED' && !quiet && (
        <span className="inline-flex items-center gap-0.5" title="AI suggested, not yet verified">
          <Sparkles size={11} aria-hidden /> AI suggested
        </span>
      )}
      {status === 'EDITED' && (
        <span className="inline-flex items-center gap-0.5 text-indigo-800" title={`Edited by ${meta?.updated_by_name ?? 'user'}`}>
          <Pencil size={11} aria-hidden /> Edited
        </span>
      )}
      {status === 'CONFIRMED' && (
        <span className="inline-flex items-center gap-0.5 font-medium text-green-800" title={`Confirmed by ${meta?.updated_by_name ?? 'user'}`}>
          <Check size={11} aria-hidden /> Confirmed
        </span>
      )}
      {status === 'REJECTED' && (
        <span className="inline-flex items-center gap-0.5 font-medium text-red-800">
          <X size={11} aria-hidden /> Rejected
        </span>
      )}
      {meta?.basis === 'INFERRED' && <span title="No documentary source: this is inferred">Inferred</span>}
      {sources.length > 0 && (
        <EvidencePopover evidence={sources}>
          <button type="button" className={cx('inline-flex items-center gap-0.5 text-indigo-800 underline-offset-2 hover:underline', quiet && 'focus:opacity-100 md:opacity-0 md:group-hover:opacity-100')} aria-label="View source">
            <FileText size={11} aria-hidden /> Source
          </button>
        </EvidencePopover>
      )}
    </span>
  );
}

export function NotProvidedChip({ onClick }: { onClick?: () => void }) {
  return (
    <button type="button" onClick={onClick} className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-900">
      <AlertTriangle size={11} aria-hidden /> Not provided in source
    </button>
  );
}

export function scrollToPath(path: string): void {
  const el = document.querySelector(`[data-path="${CSS.escape(path)}"]`) ?? document.querySelector(`[data-path="${CSS.escape(path.replace(/\[.*$/, ''))}"]`);
  if (el) {
    const folded = el.closest('details');
    if (folded) folded.open = true;
    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    const focusable = el as HTMLElement;
    focusable.setAttribute('tabindex', '-1');
    focusable.focus({ preventScroll: true });
  }
}

export const inputClass = 'w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-500 focus:border-indigo-500';
