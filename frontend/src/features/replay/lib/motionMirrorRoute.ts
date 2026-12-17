/** The confirmed shared-v1 route is already registered by P1. */
export const motionMirrorRoutePattern = '/motion-mirror';

export function validSessionRouteId(value: unknown): value is string {
  return (
    typeof value === 'string' &&
    value.length > 0 &&
    value === value.trim() &&
    value !== '.' &&
    value !== '..' &&
    !Array.from(value).some((char) => char.charCodeAt(0) < 32 || char.charCodeAt(0) === 127)
  );
}

export function motionMirrorPath(sessionId: string): string | null {
  if (!validSessionRouteId(sessionId)) return null;
  try {
    return `${motionMirrorRoutePattern}?sessionId=${encodeURIComponent(sessionId)}`;
  } catch {
    return null;
  }
}

/** Reject ambiguous selections on the confirmed query route. */
export function motionMirrorSelection(
  queryIds: readonly string[],
): { kind: 'missing' } | { kind: 'invalid' } | { kind: 'selected'; sessionId: string } {
  if (queryIds.length > 1) return { kind: 'invalid' };
  const queryId = queryIds[0];
  if (queryId === undefined) return { kind: 'missing' };
  if (!validSessionRouteId(queryId)) return { kind: 'invalid' };
  return { kind: 'selected', sessionId: queryId };
}
