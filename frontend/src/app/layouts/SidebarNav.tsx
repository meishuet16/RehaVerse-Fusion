import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../../features/auth';
import { roleNav, type NavItem } from '../routes/navigation';

/** An item is current when the path matches and, for `?tab=` items, the tab matches too. */
function isCurrent(item: NavItem, pathname: string, search: string): boolean {
  const [path, query] = item.to.split('?');
  if (pathname !== path) return false;
  if (!query) return true;
  const wanted = new URLSearchParams(query).get('tab');
  const actual = new URLSearchParams(search).get('tab') ?? 'references';
  return wanted === actual;
}

export function SidebarNav({ onNavigate }: { onNavigate?: () => void }) {
  const { user } = useAuth();
  const location = useLocation();
  if (!user) return null;
  const { sections } = roleNav[user.role];

  return (
    <nav aria-label="Main" className="rv-nav">
      {sections.map((section, index) => (
        <div key={section.label} className="rv-nav__group">
          <p className="rv-nav__group-label" id={`nav-group-${index}`}>
            <span>{section.label}</span>
          </p>
          <ul className="rv-nav__list" aria-labelledby={`nav-group-${index}`}>
            {section.items.map((item) => {
              const Icon = item.icon;
              const current = isCurrent(item, location.pathname, location.search);
              return (
                <li key={item.to}>
                  <Link
                    to={item.to}
                    aria-current={current ? 'page' : undefined}
                    className={current ? 'rv-nav__link rv-nav__link--active' : 'rv-nav__link'}
                    onClick={onNavigate}
                  >
                    <Icon className="rv-nav__icon" aria-hidden="true" />
                    <span className="rv-nav__label">{item.label}</span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </div>
      ))}
    </nav>
  );
}
