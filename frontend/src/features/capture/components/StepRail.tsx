import { Check } from 'lucide-react';
import { cx } from '../../../shared/utils/cx';

export interface RailStep {
  label: string;
  /** Short value shown under the label once chosen. */
  detail?: string;
  done: boolean;
}

interface StepRailProps {
  steps: RailStep[];
  current: number;
  onSelect: (index: number) => void;
}

/** Session progress. Every step can be opened; the record step stays locked until the others are done. */
export function StepRail({ steps, current, onSelect }: StepRailProps) {
  return (
    <nav aria-label="Session progress">
      <ol className="rv-rail">
        {steps.map((step, index) => (
          <li key={step.label}>
            <button
              type="button"
              className={cx(
                'rv-rail__step',
                index === current && 'rv-rail__step--current',
                step.done && 'rv-rail__step--done',
              )}
              aria-current={index === current ? 'step' : undefined}
              onClick={() => onSelect(index)}
            >
              <span className="rv-rail__dot" aria-hidden="true">
                {step.done ? <Check /> : index + 1}
              </span>
              <span className="rv-rail__text">
                <span className="rv-rail__label">
                  {step.label}
                  {step.done && <span className="rv-visually-hidden"> (done)</span>}
                </span>
                {step.detail && <span className="rv-rail__detail">{step.detail}</span>}
              </span>
            </button>
          </li>
        ))}
      </ol>
    </nav>
  );
}
