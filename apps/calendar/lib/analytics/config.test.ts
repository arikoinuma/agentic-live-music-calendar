/**
 * T1: when analytics is on (Beta3-D6, production only).
 *
 * The expected answers are written from the plan's rule: on only with a site id, and only in production unless the
 * override is set. Each case passes a plain object as the environment, so nothing here depends on this machine's.
 */
import { describe, expect, it } from "vitest";
import { getAnalyticsConfig } from "./config";

// A production deployment with a site id: the one combination that is on without any override.
const PROD = { APP_ENV: "prod", ANALYTICS_SITE_ID: "site-1" };

// --- production only ----------------------------------------------------------

describe("getAnalyticsConfig", () => {
  it("is on in production with a site id", () => {
    // Proves: the normal production case returns the id the script tag needs.
    expect(getAnalyticsConfig(PROD)).toEqual({ siteId: "site-1" });
  });

  it.each(["staging", "dev", "local"])("is off in %s even with a site id", (appEnv) => {
    // Proves: a variable copied onto a test environment cannot make it count.
    expect(getAnalyticsConfig({ ...PROD, APP_ENV: appEnv })).toBeNull();
  });

  it.each([undefined, "", "   "])("is off in production with the id %j", (id) => {
    // Proves: no id, no script; an empty variable is not an id.
    expect(getAnalyticsConfig({ ...PROD, ANALYTICS_SITE_ID: id })).toBeNull();
  });

  it("is turned on outside production by the override", () => {
    // Proves: the preview test (plan step 6) is possible, and only on purpose.
    const env = { ...PROD, APP_ENV: "staging", ANALYTICS_ALLOW_NONPRODUCTION: "1" };
    expect(getAnalyticsConfig(env)).toEqual({ siteId: "site-1" });
  });

  it.each(["prodution", undefined])("is off, without throwing, when APP_ENV is %j", (appEnv) => {
    // Proves: an unreadable environment means off. A throw here would take the whole layout down with it.
    const env = { ...PROD, APP_ENV: appEnv, ANALYTICS_ALLOW_NONPRODUCTION: "1" };
    expect(getAnalyticsConfig(env)).toBeNull();
  });
});
