import {
  Columns2,
  FlaskConical,
  History,
  House,
  PersonStanding,
  Settings,
  ShieldCheck,
  type LucideIcon,
} from 'lucide-react';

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

export type NavGroup = 'practice' | 'workspaces' | 'preferences';

export interface NavItem {
  path: string;
  label: string;
  icon: LucideIcon;
  group: NavGroup;
  /** Shown as a lock badge. The real boundary is server-side authorisation. */
  restricted?: boolean;
  end?: boolean;
}

export const navItems: NavItem[] = [
  { path: paths.overview, label: 'Overview', icon: House, group: 'practice', end: true },
  { path: paths.exercises, label: 'Exercises', icon: PersonStanding, group: 'practice' },
  { path: paths.motionMirror, label: 'MotionMirror', icon: Columns2, group: 'practice' },
  { path: paths.sessions, label: 'My Sessions', icon: History, group: 'practice' },
  {
    path: paths.supervisor,
    label: 'Supervisor Workspace',
    icon: ShieldCheck,
    group: 'workspaces',
    restricted: true,
  },
  { path: paths.research, label: 'Research Lab', icon: FlaskConical, group: 'workspaces' },
  { path: paths.settings, label: 'Settings', icon: Settings, group: 'preferences' },
];

export const navGroupLabels: Record<NavGroup, string> = {
  practice: 'Practice',
  workspaces: 'Workspaces',
  preferences: 'Preferences',
};
