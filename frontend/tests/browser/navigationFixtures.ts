import { fixture } from '../poc/sharedAnalysisFixture';

/** Browser-test-only HTTP responses. Never imported by application code. */
export function navigationResponse(path: string): Response {
  const json = (data: unknown, status = 200) =>
    new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
  const envelope = (data: unknown) => json({ data, request_id: null });
  if (path === '/api/v1/exercises')
    return envelope([
      {
        exercise_id: 'FORWARD_ARM_RAISE',
        label: 'Forward Arm Raise',
        summary: 'Raise one arm forward and upward in front of the body.',
      },
      {
        exercise_id: 'SHOULDER_ABDUCTION',
        label: 'Shoulder Abduction',
        summary: 'Raise one arm out to the side and upward.',
      },
    ]);
  const analyses = ['first', 'second'].map((id) => {
    const { data } = fixture();
    data.binding.session_id = id;
    data.binding.analysis_id = 'analysis-' + id;
    data.prepared.binding = { ...data.binding };
    return data;
  });
  const sessions = analyses.map((analysis) => ({
    binding: analysis.binding,
    status: 'SAVED',
    created_at: '2026-12-17T12:00:00Z',
  }));
  if (path === '/api/v1/sessions') return envelope(sessions);
  const match = path.match(/^\/api\/v1\/sessions\/([^/]+)(?:\/(replay|reviews))?$/);
  const index = match ? sessions.findIndex((session) => session.binding.session_id === match[1]) : -1;
  if (index < 0) return json({ error: { code: 'NOT_FOUND', message: 'Unavailable' }, request_id: null }, 404);
  const analysis = analyses[index];
  if (match?.[2] === 'replay') return envelope(analysis);
  if (match?.[2] === 'reviews')
    return envelope({
      binding: analysis.binding,
      revision: 0,
      original_statements: analysis.statements,
      events: [],
    });
  return envelope(sessions[index]);
}
