import type { DisplayEdge, DisplayFrame } from '../lib/displayFrames';
import { SkeletonRenderer } from './SkeletonRenderer';
import { SkeletonViewport } from './SkeletonViewport';

interface Props {
  reference: DisplayFrame | null;
  attempt: DisplayFrame | null;
  edges: readonly DisplayEdge[];
  provenance: 'SYNTHETIC' | 'APPROVED_INPUT';
}

/** Isolated reusable preview. No demo data or bypass is mounted on the user route. */
export function DualSkeletonPreview({ reference, attempt, edges, provenance }: Props) {
  return (
    <section aria-label="Movement comparison">
      {provenance === 'SYNTHETIC' && (
        <p role="status">Synthetic demonstration — not a recorded user session.</p>
      )}
      <div className="rv-replay-stage__views">
        <SkeletonViewport
          label="Reference"
          series="reference"
          footer={
            <p>Original time: {reference ? `${(reference.tMs / 1000).toFixed(3)} s` : 'Unavailable'}</p>
          }
        >
          <SkeletonRenderer frame={reference} edges={edges} label="Reference skeleton" series="reference" />
        </SkeletonViewport>
        <SkeletonViewport
          label="Your movement"
          series="attempt"
          footer={<p>Original time: {attempt ? `${(attempt.tMs / 1000).toFixed(3)} s` : 'Unavailable'}</p>}
        >
          <SkeletonRenderer frame={attempt} edges={edges} label="Attempt skeleton" series="attempt" />
        </SkeletonViewport>
      </div>
    </section>
  );
}
