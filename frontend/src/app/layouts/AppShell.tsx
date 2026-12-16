import { Menu } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, Outlet, useLocation } from 'react-router-dom';
import { BrandMark, Button, Dialog } from '../../shared/components';
import { AccountMenu } from './AccountMenu';
import { paths } from '../routes/navigation';
import { SidebarNav } from './SidebarNav';
import './AppShell.css';

function Brand() {
  return (
    <Link to={paths.overview} className="rv-brand" aria-label="RehaVerse Fusion — Overview">
      <BrandMark size={38} />
      <span className="rv-brand__text">
        <span className="rv-brand__name">RehaVerse</span>
        <span className="rv-brand__sub">Movement comparison</span>
      </span>
    </Link>
  );
}

function SidebarFooter({
  variant = 'popover',
  onAccountOpenChange,
  onNavigate,
}: {
  variant?: 'popover' | 'inline';
  onAccountOpenChange?: (open: boolean) => void;
  onNavigate?: () => void;
}) {
  return (
    <>
      <div className="rv-sidebar__account">
        <AccountMenu variant={variant} onOpenChange={onAccountOpenChange} onNavigate={onNavigate} />
      </div>
      <div className="rv-sidebar__footer">
        <p className="rv-sidebar__disclaimer">
          Movement comparison for practice and review. Not a medical device.
        </p>
      </div>
    </>
  );
}

export function AppShell() {
  const [menuOpen, setMenuOpen] = useState(false);
  // The desktop sidebar is a slim icon rail that expands while hovered or focused.
  const [expanded, setExpanded] = useState(false);
  // Keep the rail open while the account menu is open, so it does not collapse under the pointer.
  const [accountOpen, setAccountOpen] = useState(false);
  const location = useLocation();

  // Move focus to the main region after navigation so screen-reader users land on new content.
  useEffect(() => {
    document.getElementById('main-content')?.focus({ preventScroll: true });
    window.scrollTo?.({ top: 0 });
  }, [location.pathname]);

  return (
    <div className="rv-shell">
      <a href="#main-content" className="rv-skip-link">
        Skip to content
      </a>

      <aside
        className={expanded || accountOpen ? 'rv-sidebar rv-sidebar--expanded' : 'rv-sidebar'}
        aria-label="Application"
        onMouseEnter={() => setExpanded(true)}
        onMouseLeave={() => setExpanded(false)}
        onFocus={(event) => {
          if (event.target.matches(':focus-visible')) setExpanded(true);
        }}
        onBlur={(event) => {
          if (!event.currentTarget.contains(event.relatedTarget)) setExpanded(false);
        }}
        onKeyDown={(event) => {
          if (event.key === 'Escape') setExpanded(false);
        }}
      >
        <div className="rv-sidebar__brand">
          <Brand />
        </div>
        <SidebarNav />
        <SidebarFooter onAccountOpenChange={setAccountOpen} />
      </aside>

      <header className="rv-topbar">
        <Brand />
        <Button
          variant="ghost"
          iconOnly
          aria-label="Open navigation menu"
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen(true)}
        >
          <Menu />
        </Button>
      </header>

      <Dialog
        open={menuOpen}
        onClose={() => setMenuOpen(false)}
        title="Navigation"
        variant="drawer"
        hideTitle
      >
        <div className="rv-drawer">
          <SidebarNav onNavigate={() => setMenuOpen(false)} />
          <SidebarFooter variant="inline" onNavigate={() => setMenuOpen(false)} />
        </div>
      </Dialog>

      <main id="main-content" className="rv-main" tabIndex={-1}>
        <div className="rv-main__inner">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
