import { Info } from 'lucide-react';
import { useEffect, useId, useRef, useState } from 'react';

interface InfoTipProps {
  /** What the tip is about, used for the button's accessible name. */
  label: string;
  children: string;
}

/** Small info icon that reveals a short explanation on hover, focus or click. */
export function InfoTip({ label, children }: InfoTipProps) {
  const [pinned, setPinned] = useState(false);
  const [hovered, setHovered] = useState(false);
  const open = pinned || hovered;
  const id = useId();
  const ref = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!pinned) return;
    const close = (event: MouseEvent) => {
      if (!ref.current?.contains(event.target as Node)) setPinned(false);
    };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, [pinned]);

  return (
    <span
      ref={ref}
      className="rv-infotip"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <button
        type="button"
        className="rv-infotip__button"
        aria-label={`About ${label}`}
        aria-expanded={open}
        aria-describedby={open ? id : undefined}
        onClick={() => setPinned((value) => !value)}
        onKeyDown={(event) => event.key === 'Escape' && (setPinned(false), setHovered(false))}
      >
        <Info aria-hidden="true" />
      </button>
      {open && (
        <span id={id} role="tooltip" className="rv-infotip__bubble">
          {children}
        </span>
      )}
    </span>
  );
}
