import { getCurrentUser, type CurrentUser } from "@/shared/auth/auth";

/** Who is signed in. A hook so a real provider can make it reactive later. */
export function useCurrentUser(): CurrentUser {
  return getCurrentUser();
}
