/**
 * Authentication seam: the frontend half of api/shared/infrastructure/auth.py.
 *
 * The backend's dev stub accepts any Bearer token and answers as one fixed
 * user, so this stub sends a fixed token and knows that user. Wire your real
 * provider here (OIDC redirect, session cookie, forward-auth header, …):
 * `getAccessToken` is what the API client sends, `getCurrentUser` is who the
 * screens think is signed in. Nothing else in the app knows how auth works.
 */

export interface CurrentUser {
  id: string;
  email: string;
}

/** The identity the backend's dev stub resolves every token to. */
const DEV_USER: CurrentUser = {
  id: "00000000-0000-0000-0000-000000000001",
  email: "dev@example.com",
};

export async function getAccessToken(): Promise<string | null> {
  return import.meta.env.VITE_DEV_TOKEN ?? "dev-token";
}

export function getCurrentUser(): CurrentUser {
  return DEV_USER;
}
