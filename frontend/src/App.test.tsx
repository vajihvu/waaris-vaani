/**
 * Smoke tests for Phase 1.
 * Full component and voice tests are added in Phase 5.
 */
import { describe, it, expect } from "vitest";
import { hi } from "./i18n/hi";

describe("i18n/hi", () => {
  it("exports a welcome_title", () => {
    expect(hi.welcome_title).toBe("वारिस वाणी");
  });

  it("exports a scope_note", () => {
    expect(hi.scope_note).toContain("हिंदू");
  });

  it("exports consent_btn", () => {
    expect(hi.consent_btn).toBe("हाँ, शुरू करें");
  });

  it("exports verify_banner with legal notice", () => {
    expect(hi.verify_banner).toContain("प्रारूप");
  });
});
