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

test('starter figure is early, capped, centered, and readable in both themes', async ({ page }) => {
  await page.setViewportSize({ width: 1920, height: 1080 });
  await page.goto('/');

  const card = page.locator('.wide-figure');
  const figure = page.locator('[data-starter-figure]');
  const learningPath = page.getByRole('heading', { name: 'Learning path' });
  await expect(card).toBeVisible();
  await expect(figure).toBeVisible();

  const placement = await page.evaluate(() => {
    const visual = document.querySelector('[data-starter-figure]');
    const heading = [...document.querySelectorAll('h2')]
      .find((node) => node.textContent?.trim() === 'Learning path');
    return visual && heading
      ? Boolean(visual.compareDocumentPosition(heading) & Node.DOCUMENT_POSITION_FOLLOWING)
      : false;
  });
  expect(placement).toBe(true);
  await expect(learningPath).toBeVisible();

  const desktopBox = await card.boundingBox();
  expect(desktopBox).not.toBeNull();
  expect(desktopBox!.width).toBeLessThanOrEqual(544.5);
  const centering = await card.evaluate((element) => {
    const parent = element.parentElement!.getBoundingClientRect();
    const box = element.getBoundingClientRect();
    return Math.abs((box.left - parent.left) - (parent.right - box.right));
  });
  expect(centering).toBeLessThan(1.5);

  for (const theme of ['light', 'dark']) {
    await page.evaluate((value) => {
      document.documentElement.dataset.theme = value;
    }, theme);
    await expect(card).toBeVisible();
    await expect(figure).toBeVisible();
    const contrast = await card.evaluate((element) => {
      const channels = (value: string) =>
        value.match(/[\d.]+/g)!.slice(0, 3).map((channel) => Number(channel) / 255);
      const luminance = (value: string) => {
        const [red, green, blue] = channels(value).map((channel) =>
          channel <= 0.04045
            ? channel / 12.92
            : ((channel + 0.055) / 1.055) ** 2.4,
        );
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
      };
      const foreground = getComputedStyle(element.querySelector('strong')!).color;
      const background = getComputedStyle(element).backgroundColor;
      const lighter = Math.max(luminance(foreground), luminance(background));
      const darker = Math.min(luminance(foreground), luminance(background));
      return (lighter + 0.05) / (darker + 0.05);
    });
    expect(contrast).toBeGreaterThanOrEqual(4.5);
  }
});

test('starter figure scrolls internally on a phone without document overflow', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');

  const card = page.locator('.wide-figure');
  const region = card.getByRole('group', { name: 'See the relationship before the details' });
  await expect(region).toHaveCSS('overflow-x', 'auto');
  expect(await region.evaluate((element) => element.scrollWidth > element.clientWidth)).toBe(true);
  await region.focus();
  await expect(region).toHaveCSS('outline-width', '3px');
  expect(await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  )).toBe(false);
});
