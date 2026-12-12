import { Database, FlaskConical } from 'lucide-react';
import { Card, Notice, PageHeader, StatusLabel } from '../../shared/components';
import { useBenchmarkData } from './api/useBenchmarkData';
import { ChartContainer } from './components/ChartContainer';
import { DataStatePanel, NoResultsPanel } from './components/DataStatePanel';
import './ResearchLabPage.css';

interface BenchmarkPlan {
  id: string;
  role: string;
  title: string;
  dataset: string;
  task: string;
  models: string[];
  metrics: string;
}

/* Planned experiments, as described in the submitted project proposal. Not results. */
const benchmarks: BenchmarkPlan[] = [
  {
    id: 'KIMORE_CTS_REGRESSION',
    role: 'Primary benchmark',
    title: 'Recording-level score regression',
    dataset: 'KIMORE, Exercise 1 (Kinect skeleton sequences)',
    task: 'Predict the recording-level clinical total score from skeleton data, using five fixed subject-grouped folds.',
    models: ['Training-fold mean baseline', 'Ridge Regression', '1D CNN (trained from scratch)'],
    metrics: 'Mean absolute error with subject-bootstrap confidence intervals',
  },
  {
    id: 'UIPRMD_M07_BINARY',
    role: 'Approved fallback',
    title: 'Correct / suboptimal classification',
    dataset: 'UI-PRMD, raw movement m07 (shoulder abduction)',
    task: 'Classify repetitions as correct or suboptimal with subject-wise evaluation.',
    models: ['Majority baseline', 'Feature-based model', '1D CNN (trained from scratch)'],
    metrics: 'Macro-F1 and per-class recall',
  },
];

export default function ResearchLabPage() {
  const { data, retry } = useBenchmarkData();
  return (
    <>
      <PageHeader
        eyebrow={
          <StatusLabel tone="info" icon={<FlaskConical aria-hidden="true" />}>
            Academic workspace
          </StatusLabel>
        }
        title="Research Lab"
        description="Offline machine-learning experiments and model comparisons for the RehaVerse Fusion research track."
      />

      <div className="rv-lab">
        <Notice title="These are research benchmarks, not feedback on your movement">
          Experiments use public research datasets under their published terms. Results describe model
          performance on those datasets only and are not validated clinical performance.
        </Notice>

        <section aria-labelledby="lab-benchmarks">
          <h2 id="lab-benchmarks" className="rv-lab__section-title">
            Planned benchmarks
          </h2>
          <div className="rv-lab__grid">
            {benchmarks.map((plan) => (
              <Card key={plan.id} as="article" aria-labelledby={`plan-${plan.id}`}>
                <div className="rv-plan__top">
                  <StatusLabel tone={plan.role === 'Primary benchmark' ? 'brand' : 'neutral'}>
                    {plan.role}
                  </StatusLabel>
                  <StatusLabel tone="neutral">Not run yet</StatusLabel>
                </div>
                <h3 id={`plan-${plan.id}`} className="rv-plan__title">
                  {plan.title}
                </h3>
                <p className="rv-plan__dataset">
                  <Database aria-hidden="true" />
                  {plan.dataset}
                </p>
                <p className="rv-plan__task">{plan.task}</p>
                <dl className="rv-plan__meta">
                  <div>
                    <dt>Models compared</dt>
                    <dd>{plan.models.join(' · ')}</dd>
                  </div>
                  <div>
                    <dt>Metrics</dt>
                    <dd>{plan.metrics}</dd>
                  </div>
                </dl>
              </Card>
            ))}
          </div>
        </section>

        <ChartContainer
          title="Model comparison"
          description="Observed held-out results, compared only within the same dataset version and split."
        >
          {data.kind === 'ready' ? (
            data.runs.length === 0 ? (
              <NoResultsPanel
                title="No published results yet"
                description="Results appear here only after a run is completed, checked and approved for publication."
              />
            ) : (
              <p>{data.runs.length} published runs.</p>
            )
          ) : (
            <DataStatePanel state={data} onRetry={retry} />
          )}
        </ChartContainer>
      </div>
    </>
  );
}
