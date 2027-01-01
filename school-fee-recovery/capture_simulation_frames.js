// Live simulation: real dashboard + school-fee workflow. Sample students labelled.
// Tries published n8n webhooks first; if n8n unreachable, runs exact jsCode
// from school-fee-workflow.json against real dashboard API; mode recorded.
const { chromium } = require('../n8n-app/node_modules/playwright');
const fs = require('fs'); const path = require('path');
const FR = path.join(__dirname, 'simulation-frames'); fs.mkdirSync(FR, { recursive: true });
const wf = JSON.parse(fs.readFileSync(path.join(__dirname, 'school-fee-workflow.json'), 'utf8'));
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
const DASH = 'http://localhost:4178';
const day = n => new Date(Date.now() + n * 86400000).toISOString().slice(0, 10);
const month = new Date().toLocaleString('en-US', { month: 'long', year: 'numeric' });
(async () => {
  const browser = await chromium.launch({ executablePath:
    process.env.HOME + '/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome', args: ['--no-sandbox'] });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  async function shot(name, view) {
    await page.goto(DASH + '/', { waitUntil: 'networkidle' });
    await page.waitForTimeout(700);
    if (view) { await page.getByRole('button', { name: new RegExp(view) }).first().click(); await page.waitForTimeout(500); }
    await page.screenshot({ path: path.join(FR, name) }); console.log('shot', name);
  }
  await shot('01-dashboard-before.png');
  // 1) Voucher intake: school-set lines, sibling discount, arrears carried
  //    (Sample student; amounts are the school payload in this run)
  const voucherBody = { voucher_id: 'FEE-201', school_name: 'Sample City School',
    student_name: 'Ahmed Raza', class_name: 'Class 6-A', parent_name: 'Muhammad Raza',
    parent_phone: '0300 1234567', fee_month: month, due_date: day(3),
    fee_lines: [{ name: 'Tuition fee', amount_pkr: 6500 }, { name: 'Transport', amount_pkr: 2000 }],
    sibling_discount_pkr: 500, arrears_pkr: 3000,
    payment_options: { jazzcash: '0300-1234567', easypaisa: '0345-7654321', cash: true } };
  let mode = 'live-n8n-webhook', voucher;
  try {
    voucher = await req('POST', 'http://localhost:5678/webhook/school-voucher', voucherBody, 6000);
    if (!voucher || !voucher.voucher_id) throw new Error('webhook returned no voucher');
  } catch (e) {
    console.log('n8n webhook unavailable (' + e.message + ') - running exact node code');
    mode = 'exact-workflow-node-code';
    const v = runNode('Validate Voucher', { body: voucherBody });
    if (!v.valid) throw new Error('voucher invalid: ' + JSON.stringify(v.errors));
    voucher = runNode('Send Voucher', v);
  }
  console.log(mode, 'voucher', voucher.voucher_id, voucher.status, voucher.priority, 'Rs ' + voucher.total_pkr);
  if (voucher.status !== 'VOUCHER_SENT' || voucher.total_pkr !== 11000 || voucher.money_confirmed !== false)
    throw new Error('expected VOUCHER_SENT Rs 11,000, money not confirmed');
  await req('POST', DASH + '/api/vouchers', { ...voucher, is_sample: 1 });
  await shot('02-voucher-sent.png', 'Students');
  const ref = { voucher_id: voucher.voucher_id, student_name: voucher.student_name,
    class_name: voucher.class_name, parent_name: voucher.parent_name,
    school_name: voucher.school_name, phone: voucher.phone, due_date: voucher.due_date,
    balance_pkr: voucher.balance_pkr, total_pkr: voucher.total_pkr,
    payment_options: voucher.payment_options, reminders_sent: [] };
  async function step(webhook, node, body) {
    if (mode === 'live-n8n-webhook')
      return req('POST', 'http://localhost:5678/webhook/' + webhook, body, 6000);
    return runNode(node, { body });
  }
  // 2) Reminder ladder D-3 (due in 3 days)
  const reminder = await step('school-reminder', 'Reminder Ladder',
    { voucher: ref, step: 'D-3' });
  console.log(mode, 'reminder', reminder.status, reminder.step);
  if (reminder.status !== 'REMINDER_SENT' || reminder.step !== 'd_minus_3')
    throw new Error('expected REMINDER_SENT d_minus_3');
  await req('POST', `${DASH}/api/vouchers/${voucher.voucher_id}/reminder`, reminder);
  await shot('03-reminder-sent.png', 'Students');
  // 3) Parent replies 1 (paid): verification task only, money NOT confirmed
  const claim = await step('school-parent-reply', 'Handle Parent Reply',
    { voucher: ref, reply: '1', claimed_amount_pkr: 5000, claimed_channel: 'Cash at school office' });
  console.log(mode, 'paid claim', claim.status, 'money_confirmed=' + claim.money_confirmed);
  if (claim.status !== 'PAID_CLAIM_PENDING_VERIFICATION' ||
      claim.money_confirmed !== false || claim.receipt_sent !== false)
    throw new Error('expected paid claim pending verification, no receipt');
  await req('POST', `${DASH}/api/vouchers/${voucher.voucher_id}/parent-reply`, claim);
  await shot('04-paid-claim-verify.png', 'Tasks');
  // 4) Office verifies and records Rs 5,000 cash: receipt with balance left
  const payment = await step('school-payment', 'Record Payment + Receipt',
    { voucher: ref, amount_pkr: 5000, channel: 'cash',
      recorded_by_office: true, receipt_id: 'RCPT-201' });
  console.log(mode, 'payment', payment.status, 'balance Rs ' + payment.balance_after_pkr);
  if (payment.status !== 'PARTIAL_PAYMENT_RECORDED' || payment.balance_after_pkr !== 6000 ||
      payment.money_confirmed !== true || payment.receipt_sent !== true)
    throw new Error('expected partial payment, balance Rs 6,000, receipt sent');
  await req('POST', `${DASH}/api/vouchers/${voucher.voucher_id}/payment`, payment);
  await shot('05-receipt-balance.png', 'Students');
  // 5) Parent asks for time on the balance: installment plan for office approval
  const installment = await step('school-parent-reply', 'Handle Parent Reply',
    { voucher: { ...ref, balance_pkr: payment.balance_after_pkr }, reply: '2' });
  console.log(mode, 'installment', installment.status,
    JSON.stringify(installment.proposed_split_pkr));
  if (installment.status !== 'INSTALLMENT_REQUESTED' ||
      installment.proposed_split_pkr.join(',') !== '3000,3000')
    throw new Error('expected installment split 3000+3000');
  await req('POST', `${DASH}/api/vouchers/${voucher.voucher_id}/parent-reply`, installment);
  await shot('06-installment-request.png');
  const stats = await req('GET', DASH + '/api/stats');
  console.log('stats', JSON.stringify(stats));
  fs.writeFileSync(path.join(FR, 'simulation-responses.json'),
    JSON.stringify({ mode, voucher, reminder, claim, payment, installment, stats }, null, 2));
  await browser.close(); console.log('DONE mode=' + mode);
})().catch(e => { console.error(e); process.exit(1); });
