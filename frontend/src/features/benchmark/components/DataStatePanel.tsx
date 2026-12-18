import {
  LockKeyhole,
  UserRound,
  CloudOff,
  FileWarning,
  PlugZap,
  RefreshCw,
  SearchX,
  TriangleAlert,
} from 'lucide-react';
import type { ReactNode } from 'react';
import { Button, EmptyState, Skeleton } from '../../../shared/components';
import type { LabDataState } from '../api/useBenchmarkData';

interface StateCopy {
  icon: ReactNode;
  title: string;
  description: string;
  retry: boolean;
}

const COPY: Record<Exclude<LabDataState['kind'], 'loading' | 'ready'>, StateCopy> = {
  unauthorized: {
    icon: <UserRound />,
    title: 'Sign in again',
    description: 'Your session has expired. Sign in with an evaluator account to view published runs.',
    retry: true,
  },
  forbidden: {
    icon: <LockKeyhole />,
    title: 'Evaluator access required',
    description: 'This account cannot read benchmark evidence. Switch to an evaluator account to continue.',
    retry: false,
  },
  unavailable: {
    icon: <PlugZap />,
    title: 'Published results are not available here yet',
    description: 'The benchmark service or its evidence registry is unavailable. Try again shortly.',
    retry: true,
  },
  invalid: {
    icon: <FileWarning />,
    title: 'Results could not be shown',
    description:
      'The results received did not pass the Research Lab’s checks, so none of them are displayed.',
    retry: true,
  },
  network: {
    icon: <CloudOff />,
    title: 'Can’t reach RehaVerse',
    description: 'Check that RehaVerse is running and your connection is available, then try again.',
    retry: true,
  },
  error: {
    icon: <TriangleAlert />,
    title: 'Something went wrong loading results',
    description: 'No results are shown. Please try again.',
    retry: true,
  },
};

/** One honest message for every non-ready state of the published results. */
export function DataStatePanel({ state, onRetry }: { state: LabDataState; onRetry: () => void }) {
  if (state.kind === 'ready') return null;
  if (state.kind === 'loading') {
    return (
      <div className="rv-lab-loading" role="status" aria-live="polite">
        <span className="rv-visually-hidden">Loading published results…</span>
        <Skeleton width="42%" height={12} />
        {[86, 64, 74].map((w) => (
          <div key={w} className="rv-lab-loading__row">
            <Skeleton width={120} height={12} />
            <Skeleton width={`${w}%`} height={18} />
          </div>
        ))}
      </div>
    );
  }
  const copy = COPY[state.kind];
  return (
    <div role="alert" className="rv-lab-state">
      <EmptyState
        compact
        icon={copy.icon}
        title={copy.title}
        description={copy.description}
        action={
          copy.retry && (
            <Button variant="secondary" size="sm" onClick={onRetry}>
              <RefreshCw aria-hidden="true" />
              Try again
            </Button>
          )
        }
      />
    </div>
  );
}

/** Ready, but nothing has been published for this study. */
export function NoResultsPanel({ title, description }: { title: string; description: ReactNode }) {
  return (
    <div className="rv-lab-state">
      <EmptyState compact icon={<SearchX />} title={title} description={description} />
    </div>
  );
}
