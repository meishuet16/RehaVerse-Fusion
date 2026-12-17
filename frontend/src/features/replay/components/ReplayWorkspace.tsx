import { useState } from 'react';
import { Card, Notice, Tabs } from '../../../shared/components';
import { ComparisonPlayer } from './ComparisonPlayer';
import type { OriginalReplayProps } from './OriginalReplayPlayer';
import { EvidencePanel } from './EvidencePanel';
import type { EvidenceEntry } from './EvidencePanel';
import type { PhasePath } from '../lib/phaseTimeline';
import type { SuppliedDifference } from '../lib/suppliedDifferences';
import { validateSeries } from '../lib/originalTimeline';
import { replayLimitations } from '../lib/replayReadiness';
import '../MotionMirrorPage.css';
import type { Binding } from '../../../../../contracts/shared/v1/shared';
import type { AnalysisProvenance } from '../lib/analysisProvenance';

/** Controlled presentation boundary. P1 must supply authorised, validated snapshots.
 * Not a wire schema, auth check, quality engine, fetcher or production route.
 */
export type ReplayViewState = (
  | {
      sourceKey: string;
      status: 'loading' | 'rejected' | 'unavailable' | 'denied' | 'deleted' | 'malformed' | 'network';
      reason?: string;
    }
  | {
      sourceKey: string;
      status: 'ready' | 'incomplete';
      gate: 'ASSESSABLE' | 'UNASSESSABLE';
      reason?: string;
      input: OriginalReplayProps;
      alignment: PhasePath | null;
      differences?: readonly SuppliedDifference[] | null;
      evidence: readonly EvidenceEntry[];
      liveModelEnabled?: boolean;
      liveModelApproved?: boolean;
    }
) & {
  binding?: Binding;
  analysisProvenance?: AnalysisProvenance;
  summary?: {
    alignmentStatus: 'AVAILABLE' | 'PARTIAL' | 'UNAVAILABLE';
    rawCostDeg: number | null;
    meanCostDeg: number | null;
    referenceObserved: number;
    referenceReceived: number;
    attemptObserved: number;
    attemptReceived: number;
    referenceSource: string;
    attemptSource: string;
    projectionVersion: string | null;
    featureVersion: string;
  };
};

const messages = {
  loading: 'Loading selected session…',
  rejected: 'Unable to assess this attempt.',
  unavailable: 'Replay unavailable.',
  denied: 'Permission denied. Replay and feedback are unavailable.',
  deleted: 'Session deleted. Replay and feedback are unavailable.',
  malformed: 'Replay unavailable: invalid payload.',
  network: 'Replay could not be loaded. Try again.',
};

function Panels({ state }: { state: Extract<ReplayViewState, { status: 'ready' | 'incomplete' }> }) {
  const [panel, setPanel] = useState('replay');
  return (
    <Card className="rv-replay-workspace">
      {state.status === 'incomplete' && (
        <Notice title="Incomplete analysis" tone="neutral">
          {state.reason ?? 'Some analysis components are unavailable.'} This is a partial comparison.
        </Notice>
      )}
      <Tabs
        label="Comparison details"
        value={panel}
        onChange={setPanel}
        items={[
          {
            id: 'replay',
            label: 'Replay',
            content: (
              <ComparisonPlayer
                input={state.input}
                alignment={state.alignment}
                differences={state.differences}
              />
            ),
          },
          {
            id: 'evidence',
            label: 'Evidence',
            content: (
              <EvidencePanel
                entries={state.evidence}
                liveModelEnabled={state.liveModelEnabled}
                liveModelApproved={state.liveModelApproved}
              />
            ),
          },
        ]}
      />
    </Card>
  );
}

function ReplayWorkspaceContent({
  selectedSourceKey,
  state,
}: {
  selectedSourceKey: string | null;
  state: ReplayViewState | null;
}) {
  // Check identity before rendering either replay or evidence: old data is not a
  // fallback while a new request is loading, denied, rejected or deleted.
  if (!selectedSourceKey) return <p role="status">No session selected.</p>;
  if (!state || state.sourceKey !== selectedSourceKey) return <p role="status">{messages.loading}</p>;
  if (state.status !== 'ready' && state.status !== 'incomplete') {
    return (
      <p role={state.status === 'loading' ? 'status' : 'alert'}>
        {messages[state.status]} {state.reason}
      </p>
    );
  }
  if (state.gate !== 'ASSESSABLE')
    return (
      <p role="alert">
        {messages.rejected} {state.reason}
      </p>
    );
  try {
    if (
      !state.input ||
      !state.input.pause ||
      typeof state.input.pause.version !== 'string' ||
      (state.input.pause.durationMs !== null && typeof state.input.pause.durationMs !== 'number') ||
      (state.input.pause.intervals !== undefined && !Array.isArray(state.input.pause.intervals)) ||
      !['SYNTHETIC', 'APPROVED_INPUT'].includes(state.input.provenance) ||
      !Array.isArray(state.input.edges) ||
      state.input.edges.some(
        (edge) =>
          !Array.isArray(edge) || edge.length !== 2 || edge.some((id) => !Number.isSafeInteger(id) || id < 0),
      ) ||
      (state.input.sourceKey !== undefined && state.input.sourceKey !== selectedSourceKey) ||
      !Array.isArray(state.evidence)
    ) {
      throw new Error('Invalid source snapshot');
    }
    validateSeries(state.input.reference);
    validateSeries(state.input.attempt);
  } catch {
    return <p role="alert">{messages.malformed}</p>;
  }
  // A controlled caller cannot make absent replay components complete by labelling
  // them ready. Preserve valid originals, but expose the limitation explicitly.
  const limitations = replayLimitations(state.input, state.alignment);
  if (state.status === 'ready' && limitations.length) {
    return (
      <Panels
        key={selectedSourceKey}
        state={{ ...state, status: 'incomplete', reason: limitations.join(' ') }}
      />
    );
  }
  return <Panels key={selectedSourceKey} state={state} />;
}

export function ReplayWorkspace(props: { selectedSourceKey: string | null; state: ReplayViewState | null }) {
  const state = props.state?.sourceKey === props.selectedSourceKey ? props.state : null;
  const binding = state?.binding;
  const summary = state?.summary;
  const provenance = state?.analysisProvenance;
  return (
    <>
      {binding && (
        <header aria-label="Selected session">
          <h2>{binding.exercise_id === 'FORWARD_ARM_RAISE' ? 'Forward arm raise' : 'Shoulder abduction'}</h2>
          <p>
            Session {binding.session_id} · Reference {binding.reference_id}, revision{' '}
            {binding.reference_revision}
          </p>
        </header>
      )}
      {summary && (
        <section aria-label="Analysis provenance">
          <p>
            Alignment: {summary.alignmentStatus}. Raw cost: {summary.rawCostDeg ?? 'unavailable'}; mean cost:{' '}
            {summary.meanCostDeg ?? 'unavailable'}.
          </p>
          <p>
            Observed frames — reference {summary.referenceObserved}/{summary.referenceReceived}, attempt{' '}
            {summary.attemptObserved}/{summary.attemptReceived}.
          </p>
          <p>
            Sources: {summary.referenceSource} / {summary.attemptSource}. Projection:{' '}
            {summary.projectionVersion ?? 'unavailable'}. Features: {summary.featureVersion}.
          </p>
        </section>
      )}
      {provenance && (
        <details>
          <summary>Analysis versions and observation details</summary>
          <p>
            Alignment: {provenance.alignmentVersion} · {provenance.alignmentConfigVersion}
          </p>
          <p>
            Pause: {provenance.pauseVersion} · {provenance.pauseConfigVersion}
          </p>
          <p>
            Profile: {provenance.profileVersion} · Calibration:{' '}
            {provenance.calibrationVersion ?? 'unavailable'}
          </p>
          <p>
            Pipeline: {provenance.pipelineVersion} · Coordinates: {provenance.coordinateVersion} · Framing:{' '}
            {provenance.framingRevision}
          </p>
          <p>
            Quality versions: {provenance.reference.qualityVersion} / {provenance.attempt.qualityVersion}
          </p>
          <p>
            Observation gaps: {provenance.reference.gapBeforeIds.length} reference,{' '}
            {provenance.attempt.gapBeforeIds.length} attempt.
          </p>
        </details>
      )}
      <ReplayWorkspaceContent {...props} />
    </>
  );
}
