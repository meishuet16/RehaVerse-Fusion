import { Check } from 'lucide-react';
import { cx } from '../../../shared/utils/cx';
import type { ApprovedReference } from '../../auth';

interface ReferenceOptionsProps {
  references: readonly ApprovedReference[];
  selected: ApprovedReference | null;
  onSelect: (reference: ApprovedReference | null) => void;
}

/** Decorative arm-path sketches, one per card. They are not measurements. */
const sketches = [
  'M6 40 C30 40 40 8 60 8 S96 40 114 12',
  'M6 40 C30 30 50 12 70 10 S100 30 114 14',
  'M6 36 C28 36 44 14 64 12 S98 30 114 10',
];

/** Approved references for the chosen exercise, as cards with name, version and source. */
export function ReferenceOptions({ references, selected: current, onSelect }: ReferenceOptionsProps) {
  return (
    <ul className="rv-rcards" aria-label="Approved references">
      {references.map((reference, index) => {
        const selected = current?.id === reference.id && current.revision === reference.revision;
        return (
          <li key={`${reference.id}@${reference.revision}`}>
            <button
              type="button"
              className={cx('rv-rcard', selected && 'rv-rcard--selected')}
              aria-pressed={selected}
              onClick={() => onSelect(selected ? null : reference)}
            >
              <svg className="rv-rcard__sketch" viewBox="0 0 120 46" aria-hidden="true">
                <path d={sketches[index % sketches.length]} />
              </svg>
              <span className="rv-rcard__title">{reference.name}</span>
              <span className="rv-rcard__meta">
                {reference.version} · {reference.source}
              </span>
              <span className="rv-rcard__badge">Approved</span>
              <span className="rv-rcard__check" aria-hidden="true">
                {selected && <Check />}
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
