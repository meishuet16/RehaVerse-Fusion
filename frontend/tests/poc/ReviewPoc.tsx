/** Isolated synthetic story. All identities/queue/review outcomes are simulated. */
import { useRef, useState } from 'react';
import { Notice, PageHeader } from '../../src/shared/components';
import { ReviewQueuePanel } from '../../src/features/review/ReviewQueuePanel';
import type {
  ReviewView,
  ReviewDraft,
  ReviewReceipt,
  ReviewSubmit,
} from '../../src/features/review/ReviewPanel';
import { reviewIdentity } from '../../src/features/review/lib/reviewView';
import { computedAlignment, syntheticComparison } from './syntheticSketch';

function SyntheticCase({ scenario }: { scenario: string }) {
  const [selected, setSelected] = useState<string | null>(null);
  const [view, setView] = useState<ReviewView>({
    sessionId: 'SYNTHETIC-REVIEW-10',
    analysisId: 'SYNTHETIC-ANALYSIS-10',
    referenceRevision: 1,
    revision: 0,
    canWrite: scenario !== 'read-only',
    statements: [
      {
        id: 'synthetic-statement',
        text: 'Synthetic original-time pause: 1.500 s.',
        source: 'MEASURED',
        version: 'p4-internal-angle-pause-v2',
        uncertainty: 'Known synthetic angle sequence; no clinical validation.',
        refs: [
          {
            kind: 'experiment',
            id: 'P4_PHASE03_PAUSE_EXPERIMENT',
            field: 'paused_attempt.duration_ms',
            version: 'p4-internal-angle-pause-v2',
            resolved: true,
          },
        ],
      },
    ],
    history: [],
  });
  const pending = useRef<{ draft: ReviewDraft; receipt: ReviewReceipt } | null>(null);
  const submit: ReviewSubmit = async (draft, signal) => {
    if (signal.aborted) throw new DOMException('Aborted', 'AbortError');
    if (scenario === 'network' || scenario === 'conflict') return { ok: false, kind: scenario };
    if (scenario === 'denied-response' || scenario === 'deleted-response')
      return { ok: false, kind: scenario === 'denied-response' ? 'denied' : 'deleted' };
    const receipt = {
      eventId: 'SIMULATED-' + (view.revision + 1),
      sessionId: view.sessionId,
      analysisId: view.analysisId,
      referenceRevision: view.referenceRevision,
      revision: view.revision + 1,
    };
    pending.current = { draft, receipt };
    return { ok: true, committed: receipt }; // simulated receipt, NEVER a live save
  };
  const refresh = async () => {
    const update = pending.current;
    if (!update) return;
    pending.current = null;
    setView((current) => ({
      ...current,
      revision: update.receipt.revision,
      history: [
        ...current.history.map((event) =>
          update.draft.statementId && event.statementId === update.draft.statementId
            ? { ...event, superseded: true }
            : event,
        ),
        {
          id: update.receipt.eventId,
          action: update.draft.action,
          text: update.draft.text,
          reason: update.draft.reason,
          statementId: update.draft.statementId,
          sequence: update.receipt.revision,
          reviewer: 'Synthetic reviewer pseudonym',
          time: '2026-12-12T00:00:00Z',
          superseded: false,
          version: 'SIMULATED-UI-ONLY',
        },
      ],
    }));
  };
  return (
    <ReviewQueuePanel
      queue={
        scenario === 'empty'
          ? { kind: 'empty' }
          : scenario.startsWith('queue-')
            ? { kind: scenario.slice(6) as 'loading' | 'denied' | 'error' }
            : {
                kind: 'ready',
                sessions: [
                  {
                    id: view.sessionId,
                    analysisId: view.analysisId,
                    referenceRevision: 1,
                    saved: true,
                    label: 'SYNTHETIC saved-session queue example',
                  },
                ],
              }
      }
      selectedSessionId={selected}
      select={setSelected}
      submit={submit}
      refresh={refresh}
      detail={{
        sessionId: view.sessionId,
        state: { kind: 'ready', view },
        replay: {
          sourceKey: reviewIdentity(view),
          status: 'ready',
          gate: 'ASSESSABLE',
          input: syntheticComparison(),
          alignment: computedAlignment,
          evidence: [],
        },
      }}
    />
  );
}

export function ReviewPoc() {
  const [scenario, setScenario] = useState('ready');
  return (
    <main style={{ maxWidth: 1080, margin: '0 auto', padding: 24, display: 'grid', gap: 20 }}>
      <PageHeader
        eyebrow="P4 SYNTHETIC UI HARNESS"
        title="Supervisor review component story"
        description="No sign-in, real identities, server saves or persistence. Every review outcome here is simulated."
      />
      <Notice title="Synthetic review story only" tone="neutral">
        Queue, reviewer pseudonym, review timestamps and commit confirmations are test doubles. Nothing is
        saved to a server or browser storage. The actual protected Supervisor Workspace remains unavailable.
      </Notice>
      <label>
        Review test scenario{' '}
        <select value={scenario} onChange={(event) => setScenario(event.target.value)}>
          {[
            'ready',
            'read-only',
            'network',
            'conflict',
            'denied-response',
            'deleted-response',
            'queue-loading',
            'queue-denied',
            'queue-error',
            'empty',
          ].map((value) => (
            <option key={value}>{value}</option>
          ))}
        </select>
      </label>
      <SyntheticCase key={scenario} scenario={scenario} />
    </main>
  );
}
