import { Compass } from 'lucide-react';
import { ButtonLink, Card, EmptyState } from '../../shared/components';
import { paths } from './navigation';

export function NotFoundPage() {
  return (
    <Card>
      <EmptyState
        headingLevel={2}
        icon={<Compass />}
        title="We couldn't find that page"
        description="The address may be mistyped, or the page may have moved."
        action={
          <ButtonLink to={paths.overview} variant="primary">
            Go to Overview
          </ButtonLink>
        }
      />
    </Card>
  );
}
