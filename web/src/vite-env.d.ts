/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Bearer token the dev auth stub sends (src/shared/auth/auth.ts). */
  readonly VITE_DEV_TOKEN?: string;
}
