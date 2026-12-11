import type { HTMLAttributes, ReactNode } from 'react';
import { cx } from '../utils/cx';

export interface CardProps extends HTMLAttributes<HTMLElement> {
  as?: 'section' | 'div' | 'article' | 'aside';
  padded?: boolean;
  tone?: 'default' | 'muted';
}

export function Card({
  as: Tag = 'section',
  padded = true,
  tone = 'default',
  className,
  children,
  ...rest
}: CardProps) {
  return (
    <Tag
      className={cx('rv-card', padded && 'rv-card--padded', tone === 'muted' && 'rv-card--muted', className)}
      {...rest}
    >
      {children}
    </Tag>
  );
}

export interface CardHeaderProps {
  title: ReactNode;
  description?: ReactNode;
  action?: ReactNode;
  titleId?: string;
  headingLevel?: 2 | 3;
}

export function CardHeader({ title, description, action, titleId, headingLevel = 2 }: CardHeaderProps) {
  const Heading = headingLevel === 2 ? 'h2' : 'h3';
  return (
    <div className="rv-card__header">
      <div>
        <Heading id={titleId} className="rv-card__title">
          {title}
        </Heading>
        {description && <p className="rv-card__description">{description}</p>}
      </div>
      {action}
    </div>
  );
}
