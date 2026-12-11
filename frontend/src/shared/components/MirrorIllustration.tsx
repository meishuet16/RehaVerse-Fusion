/**
 * Decorative illustration of the MotionMirror idea: a reference figure and a
 * recorded figure side by side. It depicts no data and carries no result.
 */
export function MirrorIllustration() {
  return (
    <svg
      viewBox="0 0 360 260"
      aria-hidden="true"
      fill="none"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="rv-mirror-illustration"
    >
      <defs>
        <pattern id="rv-ill-grid" width="16" height="16" patternUnits="userSpaceOnUse">
          <path d="M16 0H0V16" stroke="var(--rv-teal-100)" strokeWidth="1" />
        </pattern>
      </defs>

      {/* Panels */}
      <rect x="8" y="8" width="164" height="196" rx="16" fill="var(--color-surface)" />
      <rect x="8" y="8" width="164" height="196" rx="16" fill="url(#rv-ill-grid)" opacity="0.7" />
      <rect x="8.5" y="8.5" width="163" height="195" rx="15.5" stroke="var(--color-border)" />
      <rect x="188" y="8" width="164" height="196" rx="16" fill="var(--color-surface)" />
      <rect x="188" y="8" width="164" height="196" rx="16" fill="url(#rv-ill-grid)" opacity="0.7" />
      <rect x="188.5" y="8.5" width="163" height="195" rx="15.5" stroke="var(--color-border)" />

      {/* Panel labels */}
      <circle cx="28" cy="28" r="4" fill="var(--color-series-reference)" />
      <rect x="38" y="24" width="52" height="8" rx="4" fill="var(--rv-gray-150)" />
      <circle cx="208" cy="28" r="4" fill="var(--color-series-attempt)" />
      <rect x="218" y="24" width="64" height="8" rx="4" fill="var(--rv-gray-150)" />

      {/* Reference figure — solid */}
      <g stroke="var(--color-series-reference)" strokeWidth="5">
        <path d="M90 92v52M90 144l-14 40M90 144l14 40" />
        <path d="M90 98L60 70M90 98l30-28" />
      </g>
      <circle cx="90" cy="76" r="10" fill="var(--color-series-reference)" />
      <path
        d="M58 118 A 40 40 0 0 1 56 64"
        stroke="var(--rv-teal-200)"
        strokeWidth="2"
        strokeDasharray="0.1 6"
      />

      {/* Recorded figure — dashed */}
      <g stroke="var(--color-series-attempt)" strokeWidth="5" strokeDasharray="10 6">
        <path d="M270 92v52M270 144l-14 40M270 144l14 40" />
        <path d="M270 98l-32-20M270 98l32-20" />
      </g>
      <circle cx="270" cy="76" r="10" fill="var(--color-series-attempt)" opacity="0.9" />

      {/* Timeline */}
      <rect x="8" y="220" width="344" height="32" rx="12" fill="var(--color-surface)" />
      <rect x="8.5" y="220.5" width="343" height="31" rx="11.5" stroke="var(--color-border)" />
      <rect x="44" y="234" width="292" height="4" rx="2" fill="var(--rv-gray-150)" />
      <rect x="44" y="234" width="128" height="4" rx="2" fill="var(--color-primary)" />
      <circle
        cx="172"
        cy="236"
        r="6"
        fill="var(--color-surface)"
        stroke="var(--color-primary)"
        strokeWidth="2.5"
      />
      <path d="M22 230v12l9-6z" fill="var(--color-primary)" />
    </svg>
  );
}
