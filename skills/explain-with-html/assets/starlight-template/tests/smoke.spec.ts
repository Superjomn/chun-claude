import { expect, test } from '@playwright/test';

test('starter route renders without console errors or overflow', async ({ page }) => {
  const errors: string[] = [];
  page.on('console', (message) => {
    if (message.type() === 'error') errors.push(message.text());
  });
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Start here');
  const stepper = page.locator('explainer-stepper');
  const status = stepper.locator('[data-stepper-status]');
  const range = stepper.locator('input[type="range"]');
  await expect(status).toContainText('Step 1 of 2');
  await range.focus();
  await page.keyboard.press('ArrowRight');
  await expect(range).toHaveValue('6');
  await expect(status).toContainText('Step 1 of 2');
  await stepper.focus();
  await page.keyboard.press('ArrowRight');
  await expect(status).toContainText('Step 2 of 2');
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth);
  expect(overflow).toBe(false);
  expect(errors).toEqual([]);
});
