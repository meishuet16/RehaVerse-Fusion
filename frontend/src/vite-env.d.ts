/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** API base path or URL. Defaults to `/api/v1` (proxied to FastAPI in development). */
  readonly VITE_API_BASE_URL?: string;
  /** Backend origin used by the dev/preview proxy. Defaults to http://localhost:8000. */
  readonly VITE_BACKEND_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
