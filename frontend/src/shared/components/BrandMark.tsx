interface BrandMarkProps {
  size?: number;
  title?: string;
}

/**
 * RehaVerse Fusion mark: an abstract figure whose raised arm is mirrored by a
 * lighter dashed arm — the reference and the recorded movement side by side.
 */
export function BrandMark({ size = 32, title }: BrandMarkProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      role={title ? 'img' : undefined}
      aria-hidden={title ? undefined : true}
      aria-label={title}
    >
      <rect width="32" height="32" rx="9" fill="#0e7869" />
      <rect width="32" height="32" rx="9" fill="url(#rv-mark-sheen)" />
      <defs>
        <linearGradient id="rv-mark-sheen" x1="0" y1="0" x2="0" y2="32" gradientUnits="userSpaceOnUse">
          <stop stopColor="#ffffff" stopOpacity="0.14" />
          <stop offset="1" stopColor="#ffffff" stopOpacity="0" />
        </linearGradient>
      </defs>
      <g fill="none" strokeLinecap="round" strokeLinejoin="round">
        <path d="M16 14.6c-2.6-.6-4.6-2.4-5.8-5.2" stroke="#ffffff" strokeWidth="2.2" />
        <path
          d="M16 14.6c2.6-.6 4.6-2.4 5.8-5.2"
          stroke="#9fe0cf"
          strokeWidth="2.2"
          strokeDasharray="0.1 3.4"
        />
        <path d="M16 13v8.2M16 21.2l-3.4 5M16 21.2l3.4 5" stroke="#ffffff" strokeWidth="2.2" />
      </g>
      <circle cx="16" cy="9" r="2.6" fill="#ffffff" />
    </svg>
  );
}
