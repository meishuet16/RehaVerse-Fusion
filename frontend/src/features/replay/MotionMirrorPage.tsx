import { ArrowRight, Clock, GitCompareArrows, MessageSquareText } from 'lucide-react';
import { useState } from 'react';
import { paths } from '../../app/routes/navigation';
import { ButtonLink, Card, CardHeader, EmptyState, Notice, PageHeader, Tabs } from '../../shared/components';
import { ReplayTimeline } from './components/ReplayTimeline';
import { SkeletonViewport } from './components/SkeletonViewport';
import './MotionMirrorPage.css';

type ReplayMode = 'original' | 'aligned';

const modeDescriptions: Record<ReplayMode, string> = {
  original:
    'Plays both movements on their real recorded clocks, so pauses and speed differences stay visible.',
  aligned:
    'Matches the phases of the two movements with Dynamic Time Warping, so you can compare shape at each stage. Timing is not preserved in this view.',
};

function ReplayStage({ mode }: { mode: ReplayMode }) {
  return (
    <div className="rv-replay-stage">
      <p className="rv-replay-stage__description">{modeDescriptions[mode]}</p>
      <div className="rv-replay-stage__views">
        <SkeletonViewport label="Reference" series="reference" />
        <SkeletonViewport label="Your movement" series="attempt" />
      </div>
      <ReplayTimeline />
    </div>
  );
}

export default function MotionMirrorPage() {
  const [mode, setMode] = useState<ReplayMode>('original');

  return (
    <>
      <PageHeader
        eyebrow="Replay"
        title="MotionMirror"
        description="Compare a recorded movement with its reference, side by side."
        actions={
          <ButtonLink to={paths.sessions} variant="secondary" trailingIcon={<ArrowRight />}>
            Choose a session
          </ButtonLink>
        }
      />

      <div className="rv-mirror">
        <Card className="rv-mirror__main" aria-label="Replay">
          <Tabs
            label="Replay mode"
            value={mode}
            onChange={(id) => setMode(id as ReplayMode)}
            items={[
              {
                id: 'original',
                label: 'Original timing',
                icon: <Clock aria-hidden="true" />,
                content: <ReplayStage mode="original" />,
              },
              {
                id: 'aligned',
                label: 'DTW-aligned phase',
                icon: <GitCompareArrows aria-hidden="true" />,
                content: <ReplayStage mode="aligned" />,
              },
            ]}
          />
        </Card>

        <div className="rv-mirror__side">
          <Card aria-labelledby="mirror-feedback">
            <CardHeader titleId="mirror-feedback" title="Feedback" headingLevel={2} />
            <EmptyState
              compact
              icon={<MessageSquareText />}
              title="No session selected"
              description="Estimated movement differences, the review priority and the rules behind them will appear here."
            />
          </Card>
          <Notice title="How to read MotionMirror" tone="neutral">
            The reference is drawn with a solid line and your movement with a dashed line. Differences are
            estimates from webcam tracking, not clinical measurements.
          </Notice>
        </div>
      </div>
    </>
  );
}
