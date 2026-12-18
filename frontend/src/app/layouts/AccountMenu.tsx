import { ChevronUp, LogOut, Settings } from 'lucide-react';
import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react';
import { createPortal } from 'react-dom';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../features/auth';
import { paths } from '../routes/navigation';

function initials(name: string): string {
  const letters = name
    .split(/\s+/)
    .filter(Boolean)
    .map((word) => word[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();
  return letters || '?';
}

interface AccountMenuProps {
  /** `popover` is the desktop rail; `inline` lists the actions directly (mobile drawer). */
  variant?: 'popover' | 'inline';
  /** Reports whether the menu is open so the sidebar can stay expanded while it is. */
  onOpenChange?: (open: boolean) => void;
  onNavigate?: () => void;
}

export function AccountMenu({ variant = 'popover', onOpenChange, onNavigate }: AccountMenuProps) {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [anchor, setAnchor] = useState<{ left: number; bottom: number } | null>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const menuId = useId();

  useEffect(() => {
    onOpenChange?.(open);
  }, [open, onOpenChange]);

  useEffect(() => {
    if (!open) return;
    const close = (event: MouseEvent) => {
      const target = event.target as Node;
      if (menuRef.current?.contains(target) || buttonRef.current?.contains(target)) return;
      setOpen(false);
    };
    document.addEventListener('mousedown', close);
    menuRef.current?.querySelector<HTMLElement>('[role="menuitem"]')?.focus();
    return () => document.removeEventListener('mousedown', close);
  }, [open]);

  if (!user) return null;

  const handleSignOut = () => {
    setOpen(false);
    onNavigate?.();
    void signOut();
    navigate(paths.login, { replace: true });
  };

  if (variant === 'inline') {
    return (
      <div className="rv-account-inline">
        <div className="rv-account-inline__who">
          <span className="rv-avatar" aria-hidden="true">
            {initials(user.displayName)}
          </span>
          <span className="rv-account__text">
            <strong>{user.displayName}</strong>
            <small>{user.role}</small>
          </span>
        </div>
        <Link to={paths.settings} className="rv-account-menu__item" onClick={onNavigate}>
          <Settings aria-hidden="true" />
          Settings
        </Link>
        <button
          type="button"
          className="rv-account-menu__item rv-account-menu__item--danger"
          onClick={handleSignOut}
        >
          <LogOut aria-hidden="true" />
          Sign out
        </button>
      </div>
    );
  }

  const toggle = () => {
    if (!open && buttonRef.current) {
      const rect = buttonRef.current.getBoundingClientRect();
      setAnchor({ left: rect.left, bottom: window.innerHeight - rect.top + 8 });
    }
    setOpen((value) => !value);
  };

  const onMenuKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const items = Array.from(menuRef.current?.querySelectorAll<HTMLElement>('[role="menuitem"]') ?? []);
    const index = items.indexOf(document.activeElement as HTMLElement);
    if (event.key === 'Escape') {
      event.preventDefault();
      setOpen(false);
      buttonRef.current?.focus();
    } else if (event.key === 'ArrowDown') {
      event.preventDefault();
      items[(index + 1) % items.length]?.focus();
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      items[(index - 1 + items.length) % items.length]?.focus();
    }
  };

  return (
    <>
      <button
        ref={buttonRef}
        type="button"
        className="rv-account"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        aria-label={`Account menu for ${user.displayName}`}
        onClick={toggle}
      >
        <span className="rv-avatar" aria-hidden="true">
          {initials(user.displayName)}
        </span>
        <span className="rv-account__text">
          <strong>{user.displayName}</strong>
          <small>{user.role}</small>
        </span>
        <ChevronUp className="rv-account__chevron" aria-hidden="true" />
      </button>
      {open &&
        anchor &&
        createPortal(
          <div
            ref={menuRef}
            id={menuId}
            role="menu"
            aria-label="Account"
            className="rv-account-menu"
            style={{ left: anchor.left, bottom: anchor.bottom }}
            onKeyDown={onMenuKeyDown}
          >
            <div className="rv-account-menu__head">
              <span className="rv-avatar rv-avatar--lg" aria-hidden="true">
                {initials(user.displayName)}
              </span>
              <div>
                <strong>{user.displayName}</strong>
                {user.email && <small>{user.email}</small>}
                <span className="rv-account-menu__pill">{user.role}</span>
              </div>
            </div>
            <hr />
            <Link
              role="menuitem"
              to={paths.settings}
              className="rv-account-menu__item"
              onClick={() => setOpen(false)}
            >
              <Settings aria-hidden="true" />
              Settings
            </Link>
            <button
              type="button"
              role="menuitem"
              className="rv-account-menu__item rv-account-menu__item--danger"
              onClick={handleSignOut}
            >
              <LogOut aria-hidden="true" />
              Sign out
            </button>
          </div>,
          document.body,
        )}
    </>
  );
}
