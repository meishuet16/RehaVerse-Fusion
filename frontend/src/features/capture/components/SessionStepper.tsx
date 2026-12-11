import { Check } from 'lucide-react';
import { cx } from '../../../shared/utils/cx';

export type StepState = 'complete' | 'current' | 'upcoming';

interface SessionStepperProps {
  steps: { label: string; state: StepState }[];
}

export function SessionStepper({ steps }: SessionStepperProps) {
  return (
    <ol className="rv-stepper" aria-label="Session progress">
      {steps.map((step, index) => (
        <li
          key={step.label}
          className={cx('rv-stepper__step', `rv-stepper__step--${step.state}`)}
          aria-current={step.state === 'current' ? 'step' : undefined}
        >
          <span className="rv-stepper__dot" aria-hidden="true">
            {step.state === 'complete' ? <Check /> : index + 1}
          </span>
          <span className="rv-stepper__label">
            {step.label}
            {step.state === 'complete' && <span className="rv-visually-hidden"> (done)</span>}
          </span>
        </li>
      ))}
    </ol>
  );
}
