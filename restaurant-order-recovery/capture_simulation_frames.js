// Live simulation: real dashboard + restaurant workflow. Sample customer/menu.
// Tries the published n8n webhook first; if n8n is not reachable, runs the
// exact jsCode from restaurant-workflow.json against the real dashboard API
// and records which path was used in webhook-responses.json (mode field).
process.env.TZ = 'Asia/Karachi';
const { chromium } = require('../n8n-app/node_modules/playwright');
const fs = require('fs'); const path = require('path');
const FR = path.join(__dirname, 'simulation-frames'); fs.mkdirSync(FR, { recursive: true });
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'restaurant-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function runNode(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
async function req(method, url, body, timeoutMs) {
  const r = await fetch(url, { method, headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
    signal: timeoutMs ? AbortSignal.timeout(timeoutMs) : undefined });
  const j = await r.json(); if (!r.ok) throw new Error(url + ' ' + JSON.stringify(j)); return j;
}
(async () => {
  const browser = await chromium.launch({ executablePath:
    process.env.HOME + '/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome', args: ['--no-sandbox'] });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  async function shot(name) {
    await page.goto('http://localhost:4174/', { waitUntil: 'networkidle' });
    await page.waitForTimeout(800);
    await page.screenshot({ path: path.join(FR, name) }); console.log('shot', name);
  }
  await shot('01-dashboard-before.png');
  // first-time COD order -> held for confirmation call
  const intakeBody = { source: 'whatsapp', name: 'Ali', phone: '0300-1234567',
    address: 'House 12, Street 3, Sargodha', payment: 'cod', is_first_order: true,
    items: [{ id: 'chicken_burger', qty: 2 }, { id: 'cold_drink', qty: 1 }] };
  let mode = 'live-n8n-webhook', order;
  try {
    order = await req('POST', 'http://localhost:5678/webhook/restaurant-order-intake', intakeBody, 8000);
    if (!order || !order.order_id) throw new Error('webhook returned no order');
  } catch (e) {
    console.log('n8n webhook unavailable (' + e.message + ') — running exact node code');
    mode = 'exact-workflow-node-code';
    const v = runNode('Validate Order vs Menu', { body: intakeBody });
    if (!v.valid) throw new Error('intake invalid: ' + JSON.stringify(v.errors));
    order = runNode('Fake-Order Guard + KOT + Confirmation', v);
  }
  console.log(mode, 'order', order.order_id, order.status, order.total);
  if (order.status !== 'HOLD_FOR_CONFIRMATION_CALL') throw new Error('expected hold status');
  await req('POST', 'http://localhost:4174/api/orders', { ...order, is_sample: 1 });
  await shot('02-order-held.png');
  // staff confirmation call done -> release to kitchen, then preparing
  await req('POST', `http://localhost:4174/api/orders/${order.order_id}/status`, { status: 'kitchen' });
  await req('POST', `http://localhost:4174/api/orders/${order.order_id}/status`, { status: 'preparing' });
  let statusMsg;
  if (mode === 'live-n8n-webhook') {
    statusMsg = await req('POST', 'http://localhost:5678/webhook/restaurant-order-status',
      { order_id: order.order_id, status: 'preparing' }, 8000);
  } else {
    statusMsg = runNode('Build Status Message', { body: { order_id: order.order_id, status: 'preparing' } });
  }
  console.log(mode, 'status', JSON.stringify(statusMsg));
  await shot('03-order-preparing.png');
  // out for delivery
  await req('POST', `http://localhost:4174/api/orders/${order.order_id}/status`, { status: 'out_for_delivery' });
  if (mode === 'live-n8n-webhook') {
    statusMsg = await req('POST', 'http://localhost:5678/webhook/restaurant-order-status',
      { order_id: order.order_id, status: 'out_for_delivery' }, 8000);
  } else {
    statusMsg = runNode('Build Status Message', { body: { order_id: order.order_id, status: 'out_for_delivery' } });
  }
  console.log(mode, 'status', JSON.stringify(statusMsg));
  await shot('04-out-for-delivery.png');
  const stats = await req('GET', 'http://localhost:4174/api/stats');
  console.log('stats', JSON.stringify(stats));
  fs.writeFileSync(path.join(FR, 'webhook-responses.json'),
    JSON.stringify({ mode, order, status_message: statusMsg, stats }, null, 2));
  await browser.close(); console.log('DONE mode=' + mode);
})().catch(e => { console.error(e); process.exit(1); });
