import {
  ClipboardCheck,
  FlaskConical,
  History,
  PersonStanding,
  ShieldCheck,
  type LucideIcon,
} from 'lucide-react';
import type { Role } from '../../features/auth';

/** Canonical route paths. Change only through P1 (shared routing owner). */
export const paths = {
  login: '/login',
  overview: '/',
  exercises: '/exercises',
  motionMirror: '/motion-mirror',
  sessions: '/sessions',
  supervisor: '/supervisor',
  research: '/research',
  settings: '/settings',
} as const;

export interface NavItem {
  /** Route path, optionally with a `?tab=` query for sections of one page. */
  to: string;
  label: string;
  icon: LucideIcon;
}

export interface NavSection {
  label: string;
  items: NavItem[];
}

export interface RoleNav {
  /** Where this role lands after signing in. */
  home: string;
  sections: NavSection[];
}

/**
 * Sidebar menu per role. This only decides what is shown: the real boundary is
 * server-side authorisation. Settings lives in the account menu, not here.
 */
export const roleNav: Record<Role, RoleNav> = {
  Trainee: {
    home: paths.exercises,
    sections: [
      {
        label: 'Practice',
        items: [
          { to: paths.exercises, label: 'Capture', icon: PersonStanding },
          { to: paths.sessions, label: 'My Sessions', icon: History },
        ],
      },
    ],
  },
  Supervisor: {
    home: `${paths.supervisor}?tab=reviews`,
    sections: [
      {
        label: 'Review',
        items: [
          { to: `${paths.supervisor}?tab=reviews`, label: 'Review Queue', icon: ShieldCheck },
          { to: paths.sessions, label: 'Sessions', icon: History },
        ],
      },
      {
        label: 'Reference',
        items: [{ to: `${paths.supervisor}?tab=references`, label: 'References', icon: ClipboardCheck }],
      },
    ],
  },
  Evaluator: {
    home: paths.research,
    sections: [
      {
        label: 'Research',
        items: [{ to: paths.research, label: 'Benchmark', icon: FlaskConical }],
      },
    ],
  },
};

export function homePathFor(role: Role): string {
  return roleNav[role].home;
}
