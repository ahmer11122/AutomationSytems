// Real dashboard screenshots (desktop + orders + mobile) for case study / docs.
const { chromium } = require('../n8n-app/node_modules/playwright');
const fs = require('fs'); const path = require('path');
const OUT = path.join(__dirname, 'screenshots'); fs.mkdirSync(OUT, { recursive: true });
(async () => {
  const browser = await chromium.launch({ executablePath:
    process.env.HOME + '/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome',
    args: ['--no-sandbox'] });
  const desktop = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await desktop.goto('http://localhost:4174/', { waitUntil: 'networkidle' });
  await desktop.waitForTimeout(900);
  await desktop.screenshot({ path: path.join(OUT, 'dashboard-desktop.png') });
  console.log('shot dashboard-desktop.png');
  await desktop.getByRole('button', { name: /Orders/ }).first().click();
  await desktop.waitForTimeout(600);
  await desktop.screenshot({ path: path.join(OUT, 'dashboard-orders.png') });
  console.log('shot dashboard-orders.png');
  const mobile = await browser.newPage({ viewport: { width: 390, height: 844 } });
  await mobile.goto('http://localhost:4174/', { waitUntil: 'networkidle' });
  await mobile.waitForTimeout(900);
  await mobile.screenshot({ path: path.join(OUT, 'dashboard-mobile.png') });
  console.log('shot dashboard-mobile.png');
  // mobile tab-by-tab overflow check
  for (const name of ['Orders', 'Kitchen', 'Activity']) {
    await mobile.locator('#burger').click();
    await mobile.getByRole('button', { name: new RegExp(name) }).first().click();
    await mobile.waitForTimeout(400);
    const over = await mobile.evaluate(() =>
      document.documentElement.scrollWidth - document.documentElement.clientWidth);
    console.log('mobile', name, 'horizontal overflow px:', over);
    await mobile.screenshot({ path: '/tmp/rest-mobile-' + name.toLowerCase() + '.png' });
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
