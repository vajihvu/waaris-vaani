/**
 * Playwright E2E test per TESTING.md §5 (no keys, stubbed SpeechRecognition).
 * Run with: npx playwright test (requires server running on http://localhost:3000)
 */

import { test, expect } from "@playwright/test";

test("full no-keys flow: consent -> sample 1 -> correction -> answer -> documents -> delete", async ({
  page,
}) => {
  // Stub SpeechRecognition so voice state machine can be exercised without a mic
  await page.addInitScript(() => {
    class FakeSpeechRecognition {
      lang = "hi-IN";
      interimResults = true;
      continuous = true;
      maxAlternatives = 1;
      onresult: ((e: unknown) => void) | null = null;
      onerror: ((e: unknown) => void) | null = null;
      onend: (() => void) | null = null;
      start() {}
      stop() {
        this.onend?.();
      }
    }
    (window as unknown as Record<string, unknown>).SpeechRecognition =
      FakeSpeechRecognition;
  });

  await page.setViewportSize({ width: 360, height: 640 });
  await page.goto("/");

  // 1. Welcome screen + demo banner
  await expect(page.getByRole("heading", { name: "वारिस वाणी" })).toBeVisible();
  await expect(page.getByText(/डेमो मोड/)).toBeVisible();

  // 2. Consent + Setup
  await page.getByRole("button", { name: "हाँ, शुरू करें" }).click();
  await page.getByLabel("मृतक का नाम बोलिए या लिखिए").fill("Ramlal");
  await page.getByRole("button", { name: "आगे बढ़ें" }).click();

  // 3. Tap Sample 1 -> tree + read-back
  await page.getByRole("button", { name: /नमूना 1/ }).click();
  await expect(page.getByText("परिवार की जाँच करें")).toBeVisible();
  await expect(page.getByText(/Suresh/)).toBeVisible();
  await expect(page.getByText(/Mahesh/)).toBeVisible();

  // 4. Correction: "Nahi, Mahesh chhota hai"
  await page.getByRole("button", { name: "हाँ, बदलना है" }).click();
  await page.getByPlaceholder("जैसे: Nahi, Mahesh chhota hai").fill("Nahi, Mahesh chhota hai");
  await page.getByRole("button", { name: "भेजें" }).click();
  await expect(page.getByText(/Mahesh.*छोटा/)).toBeVisible();

  // 5. Answer open question about mother's name
  await page.getByPlaceholder("जवाब लिखें…").fill("Kamla");
  await page.getByRole("button", { name: "भेजें" }).click();

  // 6. Acknowledge flagged & confirm -> Documents
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "ठीक है" }).click();
  await expect(page.getByText(/दस्तावेज़/)).toBeVisible();
  await expect(page.getByText(/यह प्रारूप है/)).toBeVisible();

  // 7. Delete case -> returns to welcome
  await page.getByRole("button", { name: /मेरी जानकारी हटा दो/ }).click();
  await expect(page.getByRole("heading", { name: "वारिस वाणी" })).toBeVisible();
});
