import { AlertCircle, Info, CircleSlash } from 'lucide-react';
import type { ReactNode } from 'react';
import { cx } from '../utils/cx';

/* ---------------- Status label ---------------- */

export type StatusTone = 'neutral' | 'info' | 'success' | 'warning' | 'danger' | 'brand';

interface StatusLabelProps {
  tone?: StatusTone;
  icon?: ReactNode;
  children: ReactNode;
}

/** Compact status pill. Always carries text, so meaning never depends on colour alone. */
export function StatusLabel({ tone = 'neutral', icon, children }: StatusLabelProps) {
  return (
    <span className={cx('rv-status', tone !== 'neutral' && `rv-status--${tone}`)}>
      {icon}
      {children}
    </span>
  );
}

/* ---------------- Empty state ---------------- */

interface EmptyStateProps {
  icon?: ReactNode;
  title: ReactNode;
  description?: ReactNode;
  action?: ReactNode;
  compact?: boolean;
  headingLevel?: 2 | 3;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
  compact = false,
  headingLevel = 3,
}: EmptyStateProps) {
  const Heading = headingLevel === 2 ? 'h2' : 'h3';
  return (
    <div className={cx('rv-empty', compact && 'rv-empty--compact')}>
      <div className="rv-empty__icon" aria-hidden="true">
        {icon ?? <CircleSlash />}
      </div>
      <Heading className="rv-empty__title">{title}</Heading>
      {description && <p className="rv-empty__description">{description}</p>}
      {action && <div className="rv-empty__action">{action}</div>}
    </div>
  );
}

/* ---------------- Loading ---------------- */

export function LoadingState({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="rv-loading" role="status" aria-live="polite">
      <span className="rv-spinner" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}

export function Skeleton({ width = '100%', height = 14 }: { width?: number | string; height?: number }) {
  return <span className="rv-skeleton" style={{ display: 'block', width, height }} aria-hidden="true" />;
}

/* ---------------- Inline messages ---------------- */

interface MessageProps {
  title: ReactNode;
  children?: ReactNode;
  action?: ReactNode;
}

/** A user-facing error, shown only in response to an action the user took. */
export function ErrorMessage({ title, children, action }: MessageProps) {
  return (
    <div className="rv-message rv-message--danger" role="alert">
      <AlertCircle aria-hidden="true" />
      <div>
        <p className="rv-message__title">{title}</p>
        {children && <div className="rv-message__body">{children}</div>}
        {action && <div className="rv-message__action">{action}</div>}
      </div>
    </div>
  );
}

export function Notice({
  title,
  children,
  action,
  tone = 'info',
}: MessageProps & { tone?: 'info' | 'neutral' }) {
  return (
    <div className={cx('rv-message', `rv-message--${tone}`)}>
      <Info aria-hidden="true" />
      <div>
        <p className="rv-message__title">{title}</p>
        {children && <div className="rv-message__body">{children}</div>}
        {action && <div className="rv-message__action">{action}</div>}
      </div>
    </div>
  );
}
