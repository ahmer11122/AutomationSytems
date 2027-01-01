// QA test: runs the actual Code-node JS from the workflow JSON, in pipeline order.
const fs = require('fs');
const wf = JSON.parse(fs.readFileSync(__dirname + '/house-cleaning-workflow.json', 'utf8'));
const code = {};
for (const n of wf.nodes) if (n.type === 'n8n-nodes-base.code') code[n.name] = n.parameters.jsCode;

function runNode(name, inputJson) {
  const $input = { first: () => ({ json: inputJson }) };
  return new Function('$input', code[name])($input)[0].json;
}
function pipeline(body) {
  let j = runNode('Normalize Lead', { body });
  if (!(j.phone_valid && !j.opt_out)) return { ...j, status: 'SKIPPED_INVALID_OR_OPTOUT' };
  j = runNode('Classify Intent + Score', j);
  j = runNode('Instant Quote Estimate', j);
  j = runNode('Build Reply + Follow-up Plan', j);
  return j;
}
let pass = 0, fail = 0;
const check = (label, cond) => { console.log((cond ? 'PASS' : 'FAIL') + ' ' + label); cond ? pass++ : fail++; };

// 1 missed call, full details, biweekly
let r = pipeline({ source:'missed_call', name:'Sara', phone:'+92 300 1234567', bedrooms:3, bathrooms:2, frequency:'biweekly', area:'DHA', message:'price please' });
console.log(JSON.stringify(r, null, 1));
check('missed-call HOT score>=75', r.lead_score >= 75 && r.priority.startsWith('HOT'));
check('AU quote math (70+90+50)*0.90=189 AUD', r.quote_estimate.amount === 189 && r.quote_estimate.currency === 'AUD' && r.quote_estimate.country === 'Australia');
check('reply contains AUD estimate', r.instant_reply.includes('AUD 189'));
check('followup plan day1/3/7', r.followup_plan.map(f=>f.day).join(',') === '1,3,7');

// 2 form, no details -> asks questions, no fake quote
r = pipeline({ source:'form', name:'Ali', phone:'03001234567', message:'cleaning chahiye' });
check('no details = no quote invented', r.quote_estimate === null && r.missing_details.length >= 3);
check('reply asks bedrooms', /bedroom/.test(r.instant_reply));

// 3 STOP opt-out -> skipped, no followups sent downstream
r = pipeline({ source:'whatsapp', phone:'+923001234567', message:'STOP' });
check('STOP opt-out skipped', r.status === 'SKIPPED_INVALID_OR_OPTOUT' && r.opt_out === true);

// 4 invalid phone -> skipped
r = pipeline({ source:'form', phone:'123', message:'hi' });
check('invalid phone skipped', r.status === 'SKIPPED_INVALID_OR_OPTOUT');

// 5 complaint -> owner escalation text, intent complaint
r = pipeline({ source:'whatsapp', name:'Fatima', phone:'+923211234567', message:'complaint, missed spot in kitchen' });
check('complaint intent + owner alert', r.intent === 'complaint' && /owner/i.test(r.instant_reply) && r.owner_alert.includes('complaint'));

// 6 reschedule
r = pipeline({ source:'whatsapp', phone:'+923331234567', message:'please reschedule kal nahi' });
check('reschedule intent', r.intent === 'reschedule');

// 7 job completed -> review link + recurring, no incentive wording
r = runNode('Review + Recurring Offer', { body:{ name:'Sara', phone:'+923001234567', google_review_link:'https://g.page/r/EXAMPLE/review' } });
check('review request has link, no discount-for-review', r.review_request.includes('g.page') && !/discount|free|gift/i.test(r.review_request));
check('recurring offer present', /weekly|biweekly/.test(r.recurring_offer));

// --- v1.1 hourly QA recheck edge cases ---
r = pipeline({ source:'whatsapp', phone:'+923001234567', message:'stop by tomorrow please, 2 bed cleaning' });
check('"stop by tomorrow" is NOT opt-out', r.opt_out === false && r.status !== 'SKIPPED_INVALID_OR_OPTOUT');
r = pipeline({ source:'whatsapp', name:'Fatima', phone:'+923211234567', message:'complaint, missed spot' });
check('complaint gets NO sales follow-up + owner priority', r.followup_plan.length === 0 && /OWNER/.test(r.priority));
r = pipeline({ source:'whatsapp', name:'Ali', phone:'+923331234567', message:'please reschedule' });
check('reschedule reply + no quote follow-up', /reschedule/i.test(r.instant_reply) && r.followup_plan.length === 0);
r = pipeline({ source:'form', phone:'+923001234567', bedrooms:'3 bed', bathrooms:0, message:'price' });
check('bathrooms=0 = no quote (no assumed bath)', r.quote_estimate === null && r.missing_details.includes('bathrooms'));
r = pipeline({ source:'form', phone:'+923001234567', bedrooms:3, bathrooms:2, frequency:'fortnightly', message:'price' });
check('fortnightly maps to biweekly AUD 189', r.frequency === 'biweekly' && r.quote_estimate.amount === 189);
r = pipeline({ source:'form', phone:'+923001234567', bedrooms:99, bathrooms:99, message:'price' });
check('absurd home size clamped (10 bed/8 bath)', r.bedrooms === 10 && r.bathrooms === 8);
r = runNode('Review + Recurring Offer', { body:{ name:'Sara', phone:'+923001234567' } });
check('missing review link = needs_setup, no placeholder sent', r.review_request === null && r.needs_setup.length === 1);
check('workflow has Respond Skipped node (webhook never hangs)', wf.nodes.some(n=>n.name==='Respond Skipped') && !!wf.connections['Log Invalid / Opt-out']);

console.log(`\nQA RESULT: ${pass} pass, ${fail} fail`);
process.exit(fail ? 1 : 0);
