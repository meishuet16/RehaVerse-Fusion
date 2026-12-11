import type { ReactNode } from 'react';

interface PageHeaderProps {
  title: string;
  eyebrow?: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
}

export function PageHeader({ title, eyebrow, description, actions }: PageHeaderProps) {
  return (
    <header className="rv-page-header">
      <div>
        {eyebrow && <p className="rv-page-header__eyebrow">{eyebrow}</p>}
        <h1 className="rv-page-header__title">{title}</h1>
        {description && <p className="rv-page-header__description">{description}</p>}
      </div>
      {actions && <div className="rv-page-header__actions">{actions}</div>}
    </header>
  );
}
