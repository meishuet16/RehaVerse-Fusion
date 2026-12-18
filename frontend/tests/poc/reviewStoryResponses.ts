import { fixture } from './sharedAnalysisFixture';

// Isolated responses for the separate visual test entry only.
const analysis = fixture();
analysis.data.binding.session_id = 'synthetic-session-01';
analysis.data.prepared.binding = { ...analysis.data.binding };
analysis.data.reference.source = 'CAMERA';
analysis.data.attempt.source = 'CAMERA';
const session = {
  binding: analysis.data.binding,
  status: 'SAVED',
  created_at: '2026-12-17T12:00:00Z',
};
const history = {
  binding: analysis.data.binding,
  revision: 0,
  original_statements: analysis.data.statements,
  events: [],
};

export function installReviewStoryResponses() {
  window.fetch = async (input, init) => {
    const path = String(input);
    let data: unknown;
    if (init?.method !== 'POST') {
      if (path === '/api/v1/sessions') data = [session];
      else if (path.endsWith('/synthetic-session-01')) data = session;
      else if (path.endsWith('/synthetic-session-01/replay')) data = analysis.data;
      else if (path.endsWith('/synthetic-session-01/reviews')) data = history;
    }
    return new Response(
      JSON.stringify(
        data === undefined
          ? { error: { code: 'SERVICE_UNAVAILABLE', message: 'Story only' }, request_id: null }
          : { data, request_id: null },
      ),
      { status: data === undefined ? 503 : 200 },
    );
  };
}
