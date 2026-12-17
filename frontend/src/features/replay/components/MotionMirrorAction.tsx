import { ArrowRight } from 'lucide-react';
import { useLocation } from 'react-router-dom';
import { ButtonLink } from '../../../shared/components';
import { motionMirrorPath } from '../lib/motionMirrorRoute';

/** Only saved session identifiers can open the standalone replay page. */
export function MotionMirrorAction({ sessionId }: { sessionId?: string | null }) {
  const location = useLocation();
  const to = sessionId ? motionMirrorPath(sessionId) : null;
  if (!to) return null;
  return (
    <ButtonLink
      to={to}
      size="sm"
      state={{ motionMirrorReturnTo: location.pathname + location.search + location.hash }}
      trailingIcon={<ArrowRight />}
    >
      View MotionMirror
    </ButtonLink>
  );
}
