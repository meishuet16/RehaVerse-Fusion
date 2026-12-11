import {
  ArrowRight,
  Camera,
  Check,
  Columns2,
  History,
  ListChecks,
  MessageSquareText,
  Minus,
  ShieldCheck,
} from 'lucide-react';
import { paths } from '../../app/routes/navigation';
import {
  ButtonLink,
  Card,
  CardHeader,
  EmptyState,
  ExerciseCatalog,
  MirrorIllustration,
} from '../../shared/components';
import './OverviewPage.css';

const steps = [
  {
    icon: ListChecks,
    title: 'Choose an approved reference',
    text: 'Pick an exercise and a reference movement your supervisor has approved.',
  },
  {
    icon: Camera,
    title: 'Record with your webcam',
    text: 'Movement landmarks are captured on this device. Video is not stored.',
  },
  {
    icon: Columns2,
    title: 'Compare in MotionMirror',
    text: 'See the reference and your movement side by side, in original or aligned timing.',
  },
  {
    icon: MessageSquareText,
    title: 'Get human review',
    text: 'A supervisor can add notes, correct or dismiss automated feedback.',
  },
];

const summaryItems = [
  { label: 'Completed sessions' },
  { label: 'Pending reviews' },
  { label: 'Last session' },
];

export default function OverviewPage() {
  return (
    <div className="rv-overview">
      <section className="rv-hero" aria-labelledby="overview-title">
        <div className="rv-hero__content">
          <p className="rv-hero__eyebrow">Welcome to RehaVerse Fusion</p>
          <h1 id="overview-title" className="rv-hero__title">
            Understand your movement, one session at a time.
          </h1>
          <p className="rv-hero__text">
            Record an exercise with your webcam and compare it with a reference movement approved by your
            supervisor. RehaVerse Fusion highlights estimated differences in range, trunk lean and timing, and
            explains where each piece of feedback comes from.
          </p>
          <div className="rv-hero__actions">
            <ButtonLink to={paths.exercises} variant="primary" size="lg" trailingIcon={<ArrowRight />}>
              Start a Session
            </ButtonLink>
            <ButtonLink to={paths.motionMirror} variant="ghost" size="lg">
              Explore MotionMirror
            </ButtonLink>
          </div>
        </div>
        <div className="rv-hero__visual">
          <MirrorIllustration />
        </div>
      </section>

      <div className="rv-overview__grid">
        <Card className="rv-overview__exercises" aria-labelledby="overview-exercises">
          <CardHeader
            titleId="overview-exercises"
            title="Available exercises"
            description="Each exercise is compared against a reference movement approved for you."
          />
          <ExerciseCatalog />
        </Card>

        <Card className="rv-overview__summary" aria-labelledby="overview-summary">
          <CardHeader
            titleId="overview-summary"
            title="Your activity"
            description="A summary of your saved sessions."
          />
          <dl className="rv-summary">
            {summaryItems.map((item) => (
              <div key={item.label} className="rv-summary__item">
                <dt>{item.label}</dt>
                <dd>
                  <Minus aria-hidden="true" />
                  <span className="rv-visually-hidden">Not available</span>
                </dd>
              </div>
            ))}
          </dl>
          <p className="rv-summary__note">
            Session records will appear here once session saving is available.
          </p>
        </Card>
      </div>

      <section className="rv-steps" aria-labelledby="overview-steps">
        <h2 id="overview-steps" className="rv-section-title">
          How a session works
        </h2>
        <ol className="rv-steps__list">
          {steps.map((step, index) => {
            const Icon = step.icon;
            return (
              <li key={step.title} className="rv-steps__item">
                <div className="rv-steps__marker">
                  <Icon aria-hidden="true" />
                  <span className="rv-steps__number">{index + 1}</span>
                </div>
                <h3 className="rv-steps__title">{step.title}</h3>
                <p className="rv-steps__text">{step.text}</p>
              </li>
            );
          })}
        </ol>
      </section>

      <div className="rv-overview__grid rv-overview__grid--even">
        <Card aria-labelledby="overview-recent">
          <CardHeader
            titleId="overview-recent"
            title="Recent sessions"
            action={
              <ButtonLink to={paths.sessions} variant="ghost" size="sm" trailingIcon={<ArrowRight />}>
                My Sessions
              </ButtonLink>
            }
          />
          <EmptyState
            compact
            icon={<History />}
            title="No exercise sessions recorded yet"
            description="Your recorded sessions and their review status will be listed here."
          />
        </Card>

        <Card tone="muted" aria-labelledby="overview-limits">
          <CardHeader titleId="overview-limits" title="What RehaVerse Fusion does — and doesn't do" />
          <div className="rv-limits">
            <ul className="rv-limits__list" aria-label="What it does">
              <li>
                <Check aria-hidden="true" />
                Compares your movement with an approved reference
              </li>
              <li>
                <Check aria-hidden="true" />
                Highlights estimated movement differences and review priorities
              </li>
              <li>
                <Check aria-hidden="true" />
                Keeps a supervisor in the loop for every result
              </li>
            </ul>
            <ul className="rv-limits__list rv-limits__list--not" aria-label="What it does not do">
              <li>
                <Minus aria-hidden="true" />
                Diagnose conditions or score recovery
              </li>
              <li>
                <Minus aria-hidden="true" />
                Prescribe exercises or adjust intensity
              </li>
              <li>
                <Minus aria-hidden="true" />
                Replace the judgement of a qualified professional
              </li>
            </ul>
          </div>
          <p className="rv-limits__footnote">
            <ShieldCheck aria-hidden="true" />
            Feedback describes differences from a reference, not whether a movement is safe or correct.
          </p>
        </Card>
      </div>
    </div>
  );
}
