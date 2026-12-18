import { act, fireEvent, render as testingRender, screen, waitFor } from '@testing-library/react';
import type { ReactElement, ReactNode } from 'react';
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom';
import { describe, expect, it, vi } from 'vitest';
import MotionMirrorPage from '../src/features/replay/MotionMirrorPage';
import {
  motionMirrorPath,
  motionMirrorRoutePattern,
  motionMirrorSelection,
} from '../src/features/replay/lib/motionMirrorRoute';
import { savedReplayKey } from '../src/features/replay/lib/savedReplaySnapshot';
import type { SavedReplaySnapshot } from '../src/features/replay/lib/savedReplaySnapshot';
import type { SavedReplayProvider } from '../src/features/replay/components/SavedReplayConsumer';
import { ApiError } from '../src/shared/services/apiClient';
import { computedAlignment, syntheticComparison } from './poc/syntheticSketch';
import { AuthProvider } from '../src/features/auth';
import { demoUser } from './utils';

function render(ui: ReactElement) {
  function Wrapper({ children }: { children: ReactNode }) {
    return <AuthProvider initialUser={demoUser}>{children}</AuthProvider>;
  }
  return testingRender(ui, { wrapper: Wrapper });
}

// Test-only presentation fixture. Production providers must supply an authorised projection.
function fixture(sessionId = 'session-1'): SavedReplaySnapshot {
  const selection = { sessionId, analysisId: 'analysis-1', referenceId: 'reference-1', referenceRevision: 2 };
  const key = savedReplayKey(selection);
  const versions = { pipeline: 'test', feature: 'test', coordinates: 'test' };
  return {
    ...selection,
    formatVersion: 'p4-private-saved-view-v1',
    referenceVersions: versions,
    attemptVersions: versions,
    view: {
      sourceKey: key,
      status: 'ready',
      gate: 'ASSESSABLE',
      input: { ...syntheticComparison(), sourceKey: key, provenance: 'APPROVED_INPUT' },
      alignment: computedAlignment,
      evidence: [],
    },
  };
}

function mount(url: string, provider?: SavedReplayProvider) {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <Routes>
        <Route path={motionMirrorRoutePattern} element={<MotionMirrorPage provider={provider} />} />
      </Routes>
    </MemoryRouter>,
  );
}

describe('P1 route integration contract (test-only route registration)', () => {
  it('builds a session-specific path and rejects invalid or ambiguous identifiers', () => {
    expect(motionMirrorPath('session-1')).toBe('/motion-mirror?sessionId=session-1');
    expect(motionMirrorPath('a b')).toBe('/motion-mirror?sessionId=a%20b');
    const encoded = motionMirrorPath('a&b=1');
    expect(new URL(encoded!, 'http://localhost').searchParams.get('sessionId')).toBe('a&b=1');
    for (const id of ['', ' ', '.', '..', 'a\nb']) expect(motionMirrorPath(id)).toBeNull();
    expect(motionMirrorSelection([])).toEqual({ kind: 'missing' });
    expect(motionMirrorSelection(['a', 'b'])).toEqual({ kind: 'invalid' });
    expect(motionMirrorSelection(['a', 'a'])).toEqual({ kind: 'invalid' });
    expect(motionMirrorSelection(['a'])).toEqual({ kind: 'selected', sessionId: 'a' });
  });
  it.each(['Completed analysis', 'My Sessions: View Replay', 'Supervisor: selected session'])(
    'accepts the %s entry point using the same route',
    async (origin) => {
      const provider = vi.fn(async (id: string) => fixture(id));
      render(
        <MemoryRouter>
          <Routes>
            <Route path="/" element={<Link to={motionMirrorPath('session-1')!}>{origin}</Link>} />
            <Route path={motionMirrorRoutePattern} element={<MotionMirrorPage provider={provider} />} />
          </Routes>
        </MemoryRouter>,
      );
      fireEvent.click(screen.getByRole('link', { name: origin }));
      expect(await screen.findByRole('tab', { name: 'Evidence' })).toBeInTheDocument();
      expect(screen.getByRole('tab', { name: 'Original timing' })).toBeInTheDocument();
      expect(provider).toHaveBeenCalledWith('session-1', expect.any(AbortSignal));
    },
  );
  it('preserves the existing query route and never fetches without a valid identifier', async () => {
    const provider = vi.fn(async (id: string) => fixture(id));
    const missing = mount('/motion-mirror', provider);
    expect(screen.getByText('No session selected')).toBeInTheDocument();
    expect(provider).not.toHaveBeenCalled();
    missing.unmount();
    const invalid = mount('/motion-mirror?sessionId=a&sessionId=b', provider);
    expect(screen.getByRole('alert')).toHaveTextContent('conflicting');
    expect(provider).not.toHaveBeenCalled();
    invalid.unmount();
    mount('/motion-mirror?sessionId=session-1', provider);
    expect(await screen.findByRole('tab', { name: 'Evidence' })).toBeInTheDocument();
  });
  it('shows an honest unavailable state when the real endpoint is absent', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('{}', { status: 404 })),
    );
    mount('/motion-mirror?sessionId=session-1');
    expect(await screen.findByRole('alert')).toHaveTextContent('resource unavailable');
    expect(screen.queryByRole('tab', { name: 'Original timing' })).not.toBeInTheDocument();
  });
  it.each([
    [401, 'Sign-in required'],
    [403, 'Permission denied'],
    [404, 'resource unavailable'],
    [409, 'revision changed'],
    [422, 'requested replay is invalid'],
    [503, 'service is unavailable'],
    [0, 'could not be loaded'],
  ])('handles service status %i without displaying replay', async (status, message) => {
    const provider = vi.fn(async () => {
      throw new ApiError(status, 'TEST', 'private details', null);
    });
    mount('/motion-mirror?sessionId=session-1', provider);
    expect(await screen.findByRole('alert')).toHaveTextContent(message);
    expect(screen.queryByText('private details')).not.toBeInTheDocument();
    expect(screen.queryByRole('tab', { name: 'Evidence' })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Retry replay' }));
    await waitFor(() => expect(provider).toHaveBeenCalledTimes(2));
  });
  it('renders rejected analysis without a player and rejects mismatched or synthetic snapshots', async () => {
    const rejected = fixture();
    rejected.referenceVersions = {};
    rejected.attemptVersions = {};
    rejected.view = {
      sourceKey: savedReplayKey(rejected),
      status: 'rejected',
      reason: 'Analysis unavailable',
    };
    const display = mount('/motion-mirror?sessionId=session-1', async () => rejected);
    expect(await screen.findByRole('alert')).toHaveTextContent('Analysis unavailable');
    display.unmount();
    const wrong = mount('/motion-mirror?sessionId=session-1', async () => fixture('other'));
    expect(await screen.findByRole('alert')).toHaveTextContent('invalid saved payload');
    wrong.unmount();
    const synthetic = fixture();
    if (synthetic.view.status !== 'ready') throw new Error('fixture');
    synthetic.view.input.provenance = 'SYNTHETIC';
    mount('/motion-mirror?sessionId=session-1', async () => synthetic);
    expect(await screen.findByRole('alert')).toHaveTextContent('invalid saved payload');
  });
  it('clears old content and ignores a late response when the selected session changes', async () => {
    let finish!: (value: unknown) => void;
    const signals: AbortSignal[] = [];
    const provider: SavedReplayProvider = async (id, signal) => {
      signals.push(signal);
      return id === 'first'
        ? new Promise((resolve) => {
            finish = resolve;
          })
        : fixture(id);
    };
    const display = render(
      <MemoryRouter initialEntries={['/motion-mirror?sessionId=first']}>
        <Link to="/motion-mirror?sessionId=second">Next session</Link>
        <Routes>
          <Route path="/motion-mirror" element={<MotionMirrorPage provider={provider} />} />
        </Routes>
      </MemoryRouter>,
    );
    expect(screen.getByText('Loading saved replay…')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('link', { name: 'Next session' }));
    expect(await screen.findByRole('tab', { name: 'Evidence' })).toBeInTheDocument();
    expect(signals[0].aborted).toBe(true);
    await act(async () => finish(fixture('first')));
    expect(screen.getByRole('tab', { name: 'Evidence' })).toBeInTheDocument();
    display.unmount();
  });
});
