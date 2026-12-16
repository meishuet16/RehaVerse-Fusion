import { Lock } from 'lucide-react';
import { NavLink } from 'react-router-dom';
import { navGroupLabels, navItems, type NavGroup } from '../routes/navigation';

const groups: NavGroup[] = ['practice', 'workspaces', 'preferences'];

export function SidebarNav({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav aria-label="Main" className="rv-nav">
      {groups.map((group) => (
        <div key={group} className="rv-nav__group">
          <p className="rv-nav__group-label" id={`nav-group-${group}`}>
            <span>{navGroupLabels[group]}</span>
          </p>
          <ul className="rv-nav__list" aria-labelledby={`nav-group-${group}`}>
            {navItems
              .filter((item) => item.group === group)
              .map((item) => {
                const Icon = item.icon;
                return (
                  <li key={item.path}>
                    <NavLink
                      to={item.path}
                      end={item.end}
                      className={({ isActive }) =>
                        isActive ? 'rv-nav__link rv-nav__link--active' : 'rv-nav__link'
                      }
                      onClick={onNavigate}
                    >
                      <Icon className="rv-nav__icon" aria-hidden="true" />
                      <span className="rv-nav__label">{item.label}</span>
                      {item.restricted && (
                        <span className="rv-nav__badge" title="Authorised supervisors only">
                          <Lock aria-hidden="true" />
                          <span className="rv-visually-hidden">(authorised supervisors only)</span>
                        </span>
                      )}
                    </NavLink>
                  </li>
                );
              })}
          </ul>
        </div>
      ))}
    </nav>
  );
}
