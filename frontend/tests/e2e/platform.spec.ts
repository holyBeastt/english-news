import { expect, test } from "@playwright/test";

test("full learner flow: register, browse news, generate CEFR version, save vocab, take quiz, check progress", async ({
  page,
}) => {
  const uniqueEmail = `e2e-${Date.now()}@example.com`;

  // 1. Register new learner
  await page.goto("/register");
  await page.getByLabel("Display name").fill("An");
  await page.getByLabel("Email").fill(uniqueEmail);
  await page.getByLabel("Password (min 8 characters)").fill("StrongPass123!");
  await page.getByLabel("Target CEFR level").selectOption("B1");
  await page.getByRole("button", { name: "Create Account" }).click();

  // 2. Browse news feed and verify original attribution link
  await expect(
    page.getByRole("heading", { name: /Learn English Through Current News/i }),
  ).toBeVisible();
  await expect(
    page.getByText("Cities Expand Solar Microgrids for Clean Resilience"),
  ).toBeVisible();

  await page
    .getByRole("link", {
      name: "Cities Expand Solar Microgrids for Clean Resilience",
    })
    .click();

  // 3. Verify original source link & AI disclaimer, then generate A2 adaptation
  await expect(
    page.getByRole("link", { name: /View original article at Global Science Wire/i }),
  ).toHaveAttribute("href", "https://example.org/articles/solar-microgrids");
  await expect(
    page.getByText(/not official certifications/i).first(),
  ).toBeVisible();

  await page.getByRole("button", { name: "A2", exact: true }).click();
  await page.getByRole("button", { name: "Generate A2 Adaptation" }).click();

  await expect(
    page.getByRole("heading", {
      name: /\[A2\] Cities Expand Solar Microgrids for Clean Resilience/i,
    }),
  ).toBeVisible();

  // 4. Bookmark first vocabulary word
  const saveButtons = page.getByRole("button", { name: "Save word" });
  await expect(saveButtons.first()).toBeVisible();
  await saveButtons.first().click();
  await expect(page.getByText(/Saved "/i)).toBeVisible();

  // 5. Answer both quiz questions and submit
  await page.getByLabel("Global Science Wire").check();
  await page.getByLabel("A2", { exact: true }).check();
  await page.getByRole("button", { name: "Submit Quiz" }).click();
  await expect(page.getByText(/Score: 2 \/ 2 \(100%\)/i)).toBeVisible();

  // 6. Verify saved word on /vocabulary and mark mastered
  await page.getByRole("link", { name: "Vocabulary", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Saved Vocabulary" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "mastered", exact: true }).first().click();

  // 7. Verify progress dashboard reflects completed reading and mastered word
  await page.getByRole("link", { name: "Progress", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Learning Progress" }),
  ).toBeVisible();
  await expect(page.getByText("100%")).toBeVisible();

  // 8. Check /health page verifies API is reachable
  await page.goto("/health");
  await expect(page.getByText(/Frontend status:/i)).toBeVisible();
  await expect(page.getByText(/Backend API status:\s*ok/i)).toBeVisible();
});
