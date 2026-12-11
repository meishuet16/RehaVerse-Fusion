import type { ReactNode } from 'react';

interface SkeletonViewportProps {
  label: string;
  series: 'reference' | 'attempt';
  /** Rendered skeleton (future). When absent, the empty state is shown. */
  children?: ReactNode;
  emptyText?: string;
  footer?: ReactNode;
}

/**
 * Fixed-aspect container for one skeleton view in MotionMirror.
 * Owner: P4. Phase 0 renders the frame and empty state only — no skeleton data.
 */
export function SkeletonViewport({
  label,
  series,
  children,
  emptyText = 'No session selected',
  footer,
}: SkeletonViewportProps) {
  return (
    <figure className={`rv-viewport rv-viewport--${series}`}>
      <figcaption className="rv-viewport__caption">
        <span className="rv-viewport__swatch" aria-hidden="true" />
        {label}
      </figcaption>
      <div className="rv-viewport__canvas">
        {children ?? <p className="rv-viewport__empty">{emptyText}</p>}
      </div>
      {footer && <div className="rv-viewport__footer">{footer}</div>}
    </figure>
  );
}
