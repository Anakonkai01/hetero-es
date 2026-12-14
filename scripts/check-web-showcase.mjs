/**
 * Browser contract for the public entry paths, downloads and Ctrl+K palette.
 *   python3 scripts/serve-test-lab.py --web <build> --port 18087 --seed-run backend/tests/fixtures/run-d09d6ea8.json --seed-run backend/tests/fixtures/run-95b34770.json &
 *   node scripts/check-web-showcase.mjs http://127.0.0.1:18087 <fresh evidence directory>
 */
import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
const [base, output] = process.argv.slice(2);
if (!base || !output) throw Error('usage: check-web-showcase.mjs <base url> <fresh evidence directory>');
await fs.mkdir(output, { recursive: true });
const receipt = path.join(output, 'web-showcase.json');
try {
  await fs.access(receipt);
  throw Error('Evidence already exists');
} catch (error) {
  if (error.code !== 'ENOENT') throw error;
}
const browser = await chromium.launch({ headless: true });
const results = {};
const errors = [];
try {
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, locale: 'en-US' });
  await context.addInitScript(() => {
    globalThis.__HETEROES_I18N_AUDIT__ = true;
  });
  const page = await context.newPage();
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => {
    if (m.type() === 'error' && !/status of (401|404)/.test(m.text())) errors.push(m.text());
  });

  await page.goto(base + '/');
  await page.locator('.entry-choice').first().waitFor();
  assert.equal(await page.locator('.entry-choice').count(), 3);
  await page.locator('.entry-choice').first().click();
  await page.waitForURL('**/login?start=research');
  await page.getByRole('link', { name: 'Create an account' }).click();
  await page.waitForURL('**/register?start=research');
  results.intentPreserved = true;
  await page.goto(base + '/login');
  await page.locator('input[autocomplete="username"]').fill('admin');
  await page.locator('input[autocomplete="current-password"]').fill('test-admin-pass');
  await page.locator('form button[type="submit"]').click();
  await page.waitForURL((u) => !u.pathname.startsWith('/login'));
  await page.waitForURL('**/experiments');
  await page.locator('.compare-pick').first().waitFor();
  await page.keyboard.press('Control+k');
  const box = page.locator('.palette > input');
  await box.waitFor();
  assert.equal(await box.evaluate((el) => document.activeElement === el), true);
  results.paletteOpensFocused = true;
  await box.fill('thre');
  await page.getByRole('option', { name: /M2 three GPU agent acceptance v2/ }).waitFor();
  await page.keyboard.press('Enter');
  await page.waitForURL(/\/experiments\/[0-9a-f]{32}$/);
  results.paletteOpensAnExperiment = true;
  await page.keyboard.press('Control+k');
  await box.fill('downloads');
  await page.keyboard.press('Enter');
  await page.waitForURL('**/install');
  await page.getByRole('button', { name: 'Notebook', exact: true }).click();
  await page.locator('[href$=".whl"]').waitFor();
  await page.locator('[href="/notebooks/researcher.ipynb"]').first().waitFor();
  await page.locator('[href="/notebooks/heteroes-notebooks.zip"]').waitFor();
  const notebooks = page.locator('a[download][href$=".ipynb"]');
  for (const detail of await page.locator('[data-install="notebook"] details').all()) {
    if (!(await detail.evaluate((node) => node.open))) await detail.locator('summary').click();
  }
  assert.equal(new Set(await notebooks.evaluateAll((links) => links.map((link) => link.href))).size, 17);
  assert.ok(await notebooks.last().isVisible());
  assert.ok(!(await page.locator('main').innerText()).includes('`'));
  results.downloads = true;
  for (const width of [375, 768, 1280]) {
    await page.setViewportSize({ width, height: 900 });
    for (const url of ['/install', '/', '/workers', '/experiments']) {
      await page.goto(base + url);
      await page.waitForTimeout(400);
      assert.equal(
        await page.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1),
        false,
        `overflow ${url} ${width}`,
      );
    }
  }
  results.noOverflow = true;
  assert.deepEqual(errors, []);
  await fs.writeFile(
    receipt,
    JSON.stringify({ fixtureLab: true, realLab: false, gpuWork: false, ...results, browserErrors: errors }, null, 2) +
      '\n',
    { flag: 'wx' },
  );
  console.log('PASS showcase contract (fixture lab, Chromium).');
} finally {
  await browser.close();
}
