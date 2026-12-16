interface BrandMarkProps {
  size?: number;
  title?: string;
}

/**
 * RehaVerse Fusion mark: a chain of tracked joints (hip, knee, shoulder, elbow)
 * ending in an orange dot, the point where a movement is compared with its reference.
 */
export function BrandMark({ size = 32, title }: BrandMarkProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      role={title ? 'img' : undefined}
      aria-hidden={title ? undefined : true}
      aria-label={title}
    >
      <rect width="64" height="64" rx="16" fill="#111111" />
      <g fill="none" strokeLinecap="round" strokeLinejoin="round">
        <path d="M16 46L30 28l18 4 4-16" stroke="#ffffff" strokeWidth="3.6" />
      </g>
      <circle cx="16" cy="46" r="5" fill="#ffffff" />
      <circle cx="30" cy="28" r="5" fill="#ffffff" />
      <circle cx="48" cy="32" r="5" fill="#ffffff" />
      <circle cx="52" cy="16" r="5.5" fill="#e39439" />
    </svg>
  );
}
