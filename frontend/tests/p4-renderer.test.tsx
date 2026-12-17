import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { DualSkeletonPreview } from '../src/features/replay/components/DualSkeletonPreview';
import type { DisplayFrame } from '../src/features/replay/lib/displayFrames';

const frame: DisplayFrame = {
  frameId: 10,
  tMs: 500,
  usable: true,
  continuousFromPrevious: true,
  points: [
    { id: 11, x: 20, y: 30, usable: true },
    { id: 50, x: 40, y: 60, usable: true },
  ],
};
const edges = [[11, 50]] as const;

describe('P4 synthetic projected renderer (not P3 geometry validation)', () => {
  it('draws distinct supplied frames with shared projection and actual timestamps', () => {
    const attempt = { ...frame, tMs: 1500, points: [{ ...frame.points[0], x: 70 }, frame.points[1]] };
    const { container } = render(
      <DualSkeletonPreview reference={frame} attempt={attempt} edges={edges} provenance="SYNTHETIC" />,
    );
    expect(screen.getByText(/synthetic demonstration/i)).toBeInTheDocument();
    expect(screen.getByText('Original time: 0.500 s')).toBeInTheDocument();
    expect(screen.getByText('Original time: 1.500 s')).toBeInTheDocument();
    expect([...container.querySelectorAll('line')].map((line) => line.getAttribute('x1'))).toEqual([
      '20',
      '70',
    ]);
    expect(container.querySelectorAll('line')[1]).toHaveAttribute('stroke-dasharray', '3 2');
    expect(frame.points[0].x).toBe(20);
  });

  it('omits unusable joints and connected edges; absent frame is explicit', () => {
    const { container } = render(
      <DualSkeletonPreview
        reference={null}
        attempt={{ ...frame, points: [frame.points[0], { ...frame.points[1], usable: false }] }}
        edges={edges}
        provenance="SYNTHETIC"
      />,
    );
    expect(screen.getByText('Movement frame unavailable')).toBeInTheDocument();
    expect(container.querySelectorAll('line')).toHaveLength(0);
    expect(container.querySelectorAll('circle')).toHaveLength(1);
  });

  it('does not render malformed projection or duplicate joint IDs', () => {
    render(
      <DualSkeletonPreview
        reference={{ ...frame, points: [frame.points[0], frame.points[0]] }}
        attempt={{ ...frame, points: [{ ...frame.points[0], x: NaN }] }}
        edges={edges}
        provenance="SYNTHETIC"
      />,
    );
    expect(screen.getAllByText('Movement frame unavailable')).toHaveLength(2);
    expect(screen.queryByRole('img')).not.toBeInTheDocument();
  });
});
