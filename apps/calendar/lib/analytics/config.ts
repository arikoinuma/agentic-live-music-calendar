/**
 * Whether this server should put analytics on the page at all (Beta3-D6, production only).
 *
 * On only when a site id is configured AND this is production, so a variable copied onto staging cannot make it
 * count. `ANALYTICS_ALLOW_NONPRODUCTION=1` turns it on elsewhere, for the one test from a preview deployment, and
 * is removed afterwards. Read on the server, per request, by the root layout.
 */
import "server-only";
import { getAppEnv } from "@/lib/app-env";

type Env = Record<string, string | undefined>;

export function getAnalyticsConfig(env: Env = process.env): { siteId: string } | null {
  const siteId = env.ANALYTICS_SITE_ID?.trim();
  if (!siteId) return null;

  // An environment that cannot be read means off. `getAppEnv` throws, and the layout must never fail over analytics.
  let appEnv: string;
  try {
    appEnv = getAppEnv(env);
  } catch {
    return null;
  }

  return appEnv === "prod" || env.ANALYTICS_ALLOW_NONPRODUCTION === "1" ? { siteId } : null;
}
