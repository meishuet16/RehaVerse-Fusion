import type { ExerciseId } from '../types/contracts';

interface ExercisePictogramProps {
  exerciseId: ExerciseId;
  size?: number;
}

/**
 * Neutral line pictogram identifying a supported exercise category.
 * It illustrates the direction of movement only — never a target range.
 */
export function ExercisePictogram({ exerciseId, size = 88 }: ExercisePictogramProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 88 88"
      aria-hidden="true"
      fill="none"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect x="0.5" y="0.5" width="87" height="87" rx="20" fill="var(--color-primary-soft)" />
      {exerciseId === 'FORWARD_ARM_RAISE' ? <ForwardRaise /> : <Abduction />}
    </svg>
  );
}

/** Side view: arm travels forward and upward in the sagittal plane. */
function ForwardRaise() {
  return (
    <g>
      <path
        d="M47 54 A 18 18 0 0 0 62 30"
        stroke="var(--rv-teal-300)"
        strokeWidth="2"
        strokeDasharray="0.1 5"
      />
      <path d="M40 34v22M40 56l-5 16M40 56l5 16" stroke="var(--rv-gray-700)" strokeWidth="3.2" />
      <path d="M40 36l2 18" stroke="var(--rv-gray-300)" strokeWidth="3.2" />
      <path d="M40 36l18-10" stroke="var(--color-primary)" strokeWidth="3.6" />
      <circle cx="40" cy="25" r="5.2" fill="var(--rv-gray-700)" />
    </g>
  );
}

/** Front view: arms travel outward and upward in the frontal plane. */
function Abduction() {
  return (
    <g>
      <path
        d="M30 58 A 22 22 0 0 1 22 32"
        stroke="var(--rv-teal-300)"
        strokeWidth="2"
        strokeDasharray="0.1 5"
      />
      <path
        d="M58 58 A 22 22 0 0 0 66 32"
        stroke="var(--rv-teal-300)"
        strokeWidth="2"
        strokeDasharray="0.1 5"
      />
      <path d="M44 34v22M44 56l-6 16M44 56l6 16" stroke="var(--rv-gray-700)" strokeWidth="3.2" />
      <path d="M44 36L26 26M44 36l18-10" stroke="var(--color-primary)" strokeWidth="3.6" />
      <circle cx="44" cy="25" r="5.2" fill="var(--rv-gray-700)" />
    </g>
  );
}
