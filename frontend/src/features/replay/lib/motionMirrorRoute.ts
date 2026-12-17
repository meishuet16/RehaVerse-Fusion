/** P1 owns route registration. The path below is ready for coordinated adoption. */
export const motionMirrorRoutePattern = '/sessions/:sessionId/motion-mirror';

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
    return `/sessions/${encodeURIComponent(sessionId)}/motion-mirror`;
  } catch {
    return null;
  }
}

/** Accept the confirmed query route during migration and reject ambiguous selections. */
export function motionMirrorSelection(
  routeId: string | undefined,
  queryIds: readonly string[],
): { kind: 'missing' } | { kind: 'invalid' } | { kind: 'selected'; sessionId: string } {
  if (queryIds.length > 1) return { kind: 'invalid' };
  const queryId = queryIds[0];
  if (routeId === undefined && queryId === undefined) return { kind: 'missing' };
  if (
    (routeId !== undefined && !validSessionRouteId(routeId)) ||
    (queryId !== undefined && !validSessionRouteId(queryId)) ||
    (routeId !== undefined && queryId !== undefined && routeId !== queryId)
  )
    return { kind: 'invalid' };
  return { kind: 'selected', sessionId: routeId ?? queryId! };
}
