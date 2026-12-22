import { useEffect, useState } from 'react';
import { fetchReferenceRevision } from '../../shared/services/references';
import type { ApprovedReference } from '../auth';
import type { ReferenceProfile } from './lib/captureProfile';

/** `profile` is null while loading or if the read failed; `key` says which revision it belongs to. */
type Loaded = { key: string; profile: ReferenceProfile | null };

/**
 * Reads the capture profile (pipeline, framing and coordinate versions) of the exact reference
 * revision that was chosen. Fails closed: a profile only counts for the reference selected now.
 */
export function useReferenceProfile(reference: ApprovedReference | null, enabled: boolean) {
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const id = reference?.id ?? null;
  const revision = reference?.revision ?? null;
  const key = id !== null && revision !== null ? `${id}@${revision}` : null;

  useEffect(() => {
    if (!enabled || id === null || revision === null) return;
    const abort = new AbortController();
    const forKey = `${id}@${revision}`;
    fetchReferenceRevision(id, revision, abort.signal)
      .then((view) => {
        if (!view.sequence) throw new Error('Reference has no sequence');
        const { pipeline_version, framing_revision, coordinate_version } = view.sequence;
        setLoaded({ key: forKey, profile: { pipeline_version, framing_revision, coordinate_version } });
      })
      .catch(() => {
        if (!abort.signal.aborted) setLoaded({ key: forKey, profile: null });
      });
    return () => abort.abort();
  }, [enabled, id, revision]);

  const current = enabled && loaded !== null && loaded.key === key ? loaded : null;
  return {
    /** True once the read for the selected revision has finished, with or without a profile. */
    settled: current !== null,
    profile: current?.profile ?? null,
  };
}
