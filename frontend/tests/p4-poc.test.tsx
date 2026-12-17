import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { Poc } from './poc/Poc';

describe('Phase 05 isolated synthetic browser harness', () => {
  it('loads real fixture timestamps and computed path; manual seek shows distinct sketches', async () => {
    const { container } = render(<Poc />);
    expect(screen.getByRole('heading', { name: 'Synthetic MotionMirror PoC' })).toBeInTheDocument();
    fireEvent.change(screen.getByRole('slider', { name: 'Playback position' }), {
      target: { value: '1000' },
    });
    const svgs = container.querySelectorAll(
      'svg[aria-label="Reference skeleton"], svg[aria-label="Attempt skeleton"]',
    );
    expect(svgs).toHaveLength(2);
    expect(svgs[0].querySelector('circle[cx="2"]')).not.toBeNull(); // 90-degree synthetic hand
    expect(svgs[1].querySelector('circle[cx="2"]')).toBeNull(); // attempt still at 45 degrees
    const originalTab = screen.getByRole('tab', { name: 'Original timing' });
    originalTab.focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.getByRole('tab', { name: 'DTW-aligned phase' })).toHaveAttribute('aria-selected', 'true');
    fireEvent.change(screen.getByRole('slider', { name: 'Phase position' }), { target: { value: '10500' } });
    expect(screen.getByText('Original time: 2.000 s')).toBeInTheDocument();
    expect(screen.getByText('Original time: 3.500 s')).toBeInTheDocument();
    expect(screen.getByText(/Original-time pause: 1.500 s/)).toBeInTheDocument();
  });

  it('makes a missing frame and unavailable alignment explicit instead of fabricating poses', () => {
    render(<Poc />);
    fireEvent.change(screen.getByLabelText('Test scenario'), { target: { value: 'missing' } });
    fireEvent.change(screen.getByRole('slider'), { target: { value: '1000' } });
    expect(screen.getByText('Movement frame unavailable')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Aligned replay unavailable');
    fireEvent.change(screen.getByLabelText('Test scenario'), { target: { value: 'no-alignment' } });
    fireEvent.click(screen.getByRole('tab', { name: 'DTW-aligned phase' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Aligned replay unavailable');
  });
});
