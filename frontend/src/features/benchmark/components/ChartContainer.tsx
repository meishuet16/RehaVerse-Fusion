import { ChartColumn } from 'lucide-react';
import type { ReactNode } from 'react';
import { Card, CardHeader, EmptyState } from '../../../shared/components';

interface ChartContainerProps {
  title: string;
  description?: string;
  /** Rendered chart. Only pass verified aggregate results from executed runs. */
  children?: ReactNode;
  emptyTitle?: string;
  emptyDescription?: string;
}

/** Card frame for one Research Lab chart, with an honest empty state. Owner: P2. */
export function ChartContainer({
  title,
  description,
  children,
  emptyTitle = 'No verified results yet',
  emptyDescription = 'Results appear here only after an experiment has been run and its outputs checked.',
}: ChartContainerProps) {
  return (
    <Card>
      <CardHeader title={title} description={description} />
      {children ?? (
        <div className="rv-chart-empty">
          <EmptyState compact icon={<ChartColumn />} title={emptyTitle} description={emptyDescription} />
        </div>
      )}
    </Card>
  );
}
