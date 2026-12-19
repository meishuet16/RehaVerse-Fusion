import { Check, Copy, RefreshCw } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Button, Dialog, ErrorMessage, LoadingState } from '../../../shared/components';
import type { BenchmarkRun } from '../../../shared/types/contracts';
import { fetchBenchmarkRun } from '../api/benchmarkApi';
import { isFixture } from '../model/validation';
import { metricLines } from '../model/metricNames';
import { modelDefinition, type StudyDefinition } from '../model/studies';

type DetailState = { status: 'loading' } | { status: 'ready'; run: BenchmarkRun } | { status: 'error' };

function reproductionText(run: BenchmarkRun): string {
  return [
    `Run: ${run.run_id}`,
    `Study: ${run.task_id}`,
    `Dataset: ${run.dataset} ${run.dataset_version}`,
    `Split: ${run.split_id}`,
    `Model: ${run.model}`,
    `Commit: ${run.commit}`,
    `Seed: ${run.seed}`,
    `Evidence: ${run.artifact_ref}`,
  ].join('\n');
}

function fmt(value: number): string {
  return value.toFixed(2);
}

/** Loads one run from its own record; stale responses are ignored when the selection changes. */
function useRunDetail(runId: string | null) {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<{ key: string; state: DetailState } | null>(null);
  const key = `${runId}#${attempt}`;
  useEffect(() => {
    if (!runId) return;
    const controller = new AbortController();
    fetchBenchmarkRun(runId, controller.signal)
      .then((run) => {
        if (!controller.signal.aborted) setResult({ key, state: { status: 'ready', run } });
      })
      .catch(() => {
        if (!controller.signal.aborted) setResult({ key, state: { status: 'error' } });
      });
    return () => controller.abort();
  }, [runId, key]);
  const state: DetailState = result && result.key === key ? result.state : { status: 'loading' };
  return { state, retry: () => setAttempt((n) => n + 1) };
}

interface RunDetailsProps {
  study: StudyDefinition;
  runId: string | null;
  onClose: () => void;
}

export function RunDetails({ study, runId, onClose }: RunDetailsProps) {
  const { state, retry } = useRunDetail(runId);
  const [copiedFor, setCopiedFor] = useState<string | null>(null);
  const run = state.status === 'ready' ? state.run : null;
  const title = run ? modelDefinition(study, run.model).name : 'Run details';
  const copied = run !== null && copiedFor === run.run_id;

  async function copy() {
    if (!run || !navigator.clipboard) return;
    await navigator.clipboard.writeText(reproductionText(run));
    setCopiedFor(run.run_id);
  }

  return (
    <Dialog open={runId !== null} onClose={onClose} title={title}>
      {state.status === 'loading' && <LoadingState label="Loading run details…" />}
      {state.status === 'error' && (
        <ErrorMessage
          title="This run’s details could not be loaded"
          action={
            <Button variant="secondary" size="sm" onClick={retry}>
              <RefreshCw aria-hidden="true" />
              Try again
            </Button>
          }
        >
          Nothing is shown in their place.
        </ErrorMessage>
      )}
      {run && (
        <div className="rv-run">
          <p className="rv-run__lede">
            {isFixture(run) ? 'Synthetic test fixture' : 'Observed held-out result'} · {study.shortName}{' '}
            {study.title.toLowerCase()}
          </p>

          <section aria-labelledby="run-metrics" className="rv-run__section">
            <h3 id="run-metrics" className="rv-run__heading">
              Reported metrics
            </h3>
            <table className="rv-lab-table rv-run__metrics">
              <thead>
                <tr>
                  <th scope="col">Metric</th>
                  <th scope="col">Value</th>
                  <th scope="col">95% interval</th>
                </tr>
              </thead>
              <tbody>
                {metricLines(run).map((line) => (
                  <tr key={line.key}>
                    <th scope="row">{line.label}</th>
                    <td>{fmt(line.value)}</td>
                    <td>
                      {line.lower !== undefined && line.upper !== undefined
                        ? `${fmt(line.lower)}–${fmt(line.upper)}`
                        : 'Not reported'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section aria-labelledby="run-provenance" className="rv-run__section">
            <h3 id="run-provenance" className="rv-run__heading">
              Run record
            </h3>
            <dl className="rv-run__facts">
              <div>
                <dt>Evaluated on</dt>
                <dd>{run.coverage}</dd>
              </div>
              <div>
                <dt>Dataset version</dt>
                <dd>{run.dataset_version}</dd>
              </div>
              <div>
                <dt>Split</dt>
                <dd className="rv-run__mono">{run.split_id}</dd>
              </div>
              <div>
                <dt>Seed</dt>
                <dd className="rv-run__mono">{run.seed}</dd>
              </div>
              <div>
                <dt>Code version</dt>
                <dd className="rv-run__mono" title={run.commit}>
                  {run.commit.slice(0, 12)}
                </dd>
              </div>
              <div>
                <dt>Published evidence</dt>
                <dd className="rv-run__mono">{run.artifact_ref}</dd>
              </div>
              <div>
                <dt>Run</dt>
                <dd className="rv-run__mono">{run.run_id}</dd>
              </div>
            </dl>
            <div className="rv-run__copy">
              <Button variant="secondary" size="sm" onClick={copy}>
                {copied ? <Check aria-hidden="true" /> : <Copy aria-hidden="true" />}
                {copied ? 'Copied' : 'Copy run details'}
              </Button>
              <span className="rv-visually-hidden" role="status">
                {copied ? 'Run details copied' : ''}
              </span>
            </div>
          </section>

          <section aria-labelledby="run-limitations" className="rv-run__section">
            <h3 id="run-limitations" className="rv-run__heading">
              Limitations recorded with this run
            </h3>
            <ul className="rv-run__limitations">
              {run.limitations.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </Dialog>
  );
}
