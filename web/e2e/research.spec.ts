import { test, expect } from "@playwright/test";
test("dated answer, evidence drawer, withheld warning and deterministic history", async ({
  page,
}) => {
  await page.goto("/");
  await page
    .getByLabel("Collection", { exact: true })
    .selectOption("historical");
  await page.getByLabel("As-of date").fill("2017-01-07");
  await page.getByLabel("YOUR QUESTION").fill("SYNTHETIC browser question");
  await page.getByRole("button", { name: "Find an answer ↗" }).click();
  await expect(page.getByText("SYNTHETIC supported claim")).toBeVisible();
  await page.getByRole("button", { name: "Inspect evidence 1.1" }).click();
  await expect(
    page.getByRole("complementary", { name: "Evidence inspector" }),
  ).toBeFocused();
  await page.getByText("1 withheld claim · review warnings").click();
  await expect(
    page.getByText("Withheld — not part of the answer"),
  ).toBeVisible();
  await page.screenshot({
    path: "../results/runs/web-desktop.png",
    fullPage: true,
  });
  await page.getByLabel("As-of date").fill("2019-01-07");
  await expect(page.getByText("SYNTHETIC supported claim")).toHaveCount(0);
  await page.getByRole("tab", { name: "Ask & cite" }).focus();
  await page.keyboard.press("ArrowRight");
  await expect(
    page.getByRole("tab", { name: "Article history" }),
  ).toHaveAttribute("aria-selected", "true");
  await page
    .getByLabel("Reviewed provision")
    .selectOption("article/175/clause/3/proviso");
  await expect(
    page.getByText("Reviewed absence", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("For information and education. Not legal advice."),
  ).toBeVisible();
});
test("mobile layout remains within the viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  await page.screenshot({
    path: "../results/runs/web-mobile.png",
    fullPage: true,
  });
});
