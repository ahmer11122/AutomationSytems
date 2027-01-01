// Real dashboard screenshots (desktop + mobile) for case study / docs.
const { chromium } = require('../n8n-app/node_modules/playwright');
const fs = require('fs'); const path = require('path');
const OUT = path.join(__dirname, 'screenshots'); fs.mkdirSync(OUT, { recursive: true });
(async () => {
  const browser = await chromium.launch({ executablePath:
    process.env.HOME + '/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome',
    args: ['--no-sandbox'] });
  const desktop = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await desktop.goto('http://localhost:4219/', { waitUntil: 'networkidle' });
  await desktop.waitForTimeout(900);
  await desktop.screenshot({ path: path.join(OUT, 'dashboard-desktop.png') });
  console.log('shot dashboard-desktop.png');
  await desktop.getByRole('button', { name: /Appointments/ }).first().click();
  await desktop.waitForTimeout(600);
  await desktop.screenshot({ path: path.join(OUT, 'dashboard-appointments.png') });
  console.log('shot dashboard-appointments.png');
  await desktop.getByRole('button', { name: /Waitlist/ }).first().click();
  await desktop.waitForTimeout(600);
  await desktop.screenshot({ path: path.join(OUT, 'dashboard-waitlist.png') });
  console.log('shot dashboard-waitlist.png');
  const mobile = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await mobile.goto('http://localhost:4219/', { waitUntil: 'networkidle' });
  await mobile.waitForTimeout(900);
  const burger = await mobile.locator('#burger').isVisible();
  const overflow = await mobile.evaluate(() =>
    document.documentElement.scrollWidth - document.documentElement.clientWidth);
  console.log('mobile hamburger visible:', burger, 'horizontal overflow px:', overflow);
  if (!burger || overflow > 0) throw new Error('mobile check failed');
  await mobile.screenshot({ path: path.join(OUT, 'dashboard-mobile.png') });
  console.log('shot dashboard-mobile.png');
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
