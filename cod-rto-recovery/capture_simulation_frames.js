// Live simulation: actual workflow node code (cod-rto-workflow.json) driving
// the real dashboard API + UI. n8n publish is blocked on owner sign-in, so the
// exact jsCode from the workflow runs here; sample order, labelled as sample.
const { chromium } = require('../n8n-app/node_modules/playwright');
const fs = require('fs'); const path = require('path');
const FR = path.join(__dirname, 'simulation-frames'); fs.mkdirSync(FR, { recursive: true });
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'cod-rto-workflow.json'), 'utf8'));
const code = name => wf.nodes.find(n => n.name === name).parameters.jsCode;
function run(name, json) {
  const $input = { first: () => ({ json }) };
  return new Function('$input', code(name))($input)[0].json;
}
async function req(method, url, body) {
  const r = await fetch(url, { method, headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined });
  const j = await r.json(); if (!r.ok) throw new Error(url + ' ' + JSON.stringify(j)); return j;
}
const DASH = 'http://localhost:4176';
(async () => {
  const browser = await chromium.launch({ executablePath:
    process.env.HOME + '/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome', args: ['--no-sandbox'] });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  async function shot(name, view) {
    await page.goto(DASH + '/', { waitUntil: 'networkidle' });
    if (view) { await page.getByRole('button', { name: view, exact: false }).first().click(); await page.waitForTimeout(400); }
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(FR, name) }); console.log('shot', name);
  }
  await shot('01-dashboard-before.png');
  // 1) New COD order -> validate + risk -> dispatch gate holds it
  const orderIn = { order_id: 'ORD-1050', name: 'Mahnoor Aslam', phone: '0322-7654321',
    items: [{ title: 'Embroidered kurti', qty: 1 }], total_pkr: 4299, payment: 'cod',
    address: 'House 44, Street 9, Johar Town, near Emporium Mall', city: 'Lahore',
    source: 'shopify' };
  const v = run('Validate + RTO Risk', { body: { ...orderIn } });
  const intake = run('Confirmation Plan + Dispatch Gate', v);
  console.log('intake', intake.order_id, intake.status, 'dispatch', intake.dispatch_allowed,
    'risk', intake.risk_level, intake.risk_score);
  if (intake.status !== 'HELD_AWAITING_CONFIRMATION' || intake.dispatch_allowed !== false)
    throw new Error('expected held gate');
  await req('POST', DASH + '/api/orders', { ...orderIn, ...intake });
  await shot('02-order-held.png', 'Orders');
  // 2) Customer replies 1 on WhatsApp -> dispatch released
  const order = { order_id: 'ORD-1050', name: 'Mahnoor Aslam', phone: '+923227654321', total_pkr: 4299 };
  const reply = run('Handle Customer Reply', { body: { order, reply: '1' } });
  console.log('reply', reply.status, 'dispatch', reply.dispatch_allowed);
  if (reply.status !== 'CONFIRMED_RELEASED_TO_DISPATCH') throw new Error('expected confirmed');
  await req('POST', DASH + '/api/orders/ORD-1050/update', reply);
  await shot('03-confirmed.png', 'Orders');
  // 3) Courier: out for delivery
  const out = run('Handle Courier Event', { body: { order, event: 'out_for_delivery' } });
  console.log('courier', out.status);
  await req('POST', DASH + '/api/orders/ORD-1050/update', out);
  await shot('04-out-for-delivery.png', 'Orders');
  // 4) First failed attempt -> same-day recovery, not a silent return
  const ndr = run('Handle Courier Event', { body: { order, event: 'failed_attempt', attempt: 1 } });
  console.log('ndr', ndr.status);
  if (ndr.status !== 'NDR_RECOVERY_SENT') throw new Error('expected NDR recovery');
  await req('POST', DASH + '/api/orders/ORD-1050/update', ndr);
  await shot('05-ndr-recovery.png');
  // 5) Retry succeeds -> delivered, history recorded
  const del = run('Handle Courier Event', { body: { order, event: 'delivered' } });
  console.log('delivered', del.status, 'record', del.record_delivered);
  await req('POST', DASH + '/api/orders/ORD-1050/update', del);
  await shot('06-delivered.png');
  const stats = await req('GET', DASH + '/api/stats');
  console.log('stats', JSON.stringify(stats));
  fs.writeFileSync(path.join(FR, 'simulation-responses.json'),
    JSON.stringify({ intake, reply, out, ndr, delivered: del, stats }, null, 2));
  await browser.close(); console.log('DONE');
})().catch(e => { console.error(e); process.exit(1); });
