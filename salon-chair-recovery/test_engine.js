'use strict';
const e = require('./engine');
let pass = 0, fail = 0;
function check(name, cond) { if (cond) { pass++; } else { fail++; console.log('FAIL', name); } }
const H = 3600000, D = 86400000, now = Date.parse('2027-01-01T12:00:00+05:00');

check('quiet 22h', e.inQuietHours(22));
check('quiet 8h', e.inQuietHours(8));
check('not quiet 12h', !e.inQuietHours(12));
check('reminder T-24h', e.reminderDue({ status: 'booked', startMs: now + 20 * H }, now) === 'T-24h');
check('reminder T-2h', e.reminderDue({ status: 'confirmed', startMs: now + 1 * H }, now) === 'T-2h');
check('no reminder sent already', e.reminderDue({ status: 'booked', startMs: now + 20 * H, reminded24h: true }, now) === null);
check('no reminder cancelled', e.reminderDue({ status: 'cancelled', startMs: now + 1 * H }, now) === null);
check('parse confirm', e.parseReply('confirm') === 'confirm');
check('parse cancel roman', e.parseReply('Nahi aa sakta') === 'cancel');
check('parse stop', e.parseReply('STOP') === 'stop');
check('parse handoff allergy', e.parseReply('mujhe allergy ho gayi') === 'handoff');
check('parse unknown', e.parseReply('hello') === 'unknown');

const slot = { serviceFamily: 'haircut', stylistId: 's1', startMs: now + 3 * H, status: 'open', offerExpiresMs: now + 30 * 60000 };
const wl = [
  { clientId: 'c2', status: 'waiting', serviceFamily: 'haircut', stylistId: null, earliestMs: now, latestMs: now + D, joinedMs: now - H },
  { clientId: 'c1', status: 'waiting', serviceFamily: 'haircut', stylistId: 's1', earliestMs: now, latestMs: now + D, joinedMs: now - 2 * H },
  { clientId: 'c3', status: 'waiting', serviceFamily: 'facial', stylistId: null, earliestMs: now, latestMs: now + D, joinedMs: now - 3 * H },
  { clientId: 'c4', status: 'waiting', serviceFamily: 'haircut', stylistId: null, earliestMs: now, latestMs: now + D, joinedMs: now - 4 * H, optedOut: true },
];
const m = e.matchWaitlist(slot, wl);
check('waitlist match count', m.length === 2);
check('waitlist FIFO order', m[0].clientId === 'c1' && m[1].clientId === 'c2');
check('claim ok', e.claimSlot(slot, 'c1', now).ok);
check('double claim blocked', !e.claimSlot(slot, 'c2', now).ok);
const slot2 = { status: 'open', offerExpiresMs: now - 1 };
check('expired offer blocked', e.claimSlot(slot2, 'c1', now).reason === 'offer_expired');

check('rebook due haircut day23', e.rebookDue({ serviceFamily: 'haircut', completedMs: now - 23 * D }, now));
check('rebook not yet day10', !e.rebookDue({ serviceFamily: 'haircut', completedMs: now - 10 * D }, now));
check('rebook skipped if rebooked', !e.rebookDue({ serviceFamily: 'haircut', completedMs: now - 23 * D, rebooked: true }, now));
check('rebook skipped opted out', !e.rebookDue({ serviceFamily: 'haircut', completedMs: now - 23 * D, optedOut: true }, now));
check('winback 60d', e.winbackDue({ lastVisitMs: now - 65 * D, winbackTouches: 0 }, now));
check('winback second 90d', e.winbackDue({ lastVisitMs: now - 95 * D, winbackTouches: 1 }, now));
check('winback max 2 touches', !e.winbackDue({ lastVisitMs: now - 120 * D, winbackTouches: 2 }, now));
check('deposit flag 2 no-shows', e.depositFlag({ noShowCount: 2 }) === 'deposit_recommended');
check('no deposit flag 1', e.depositFlag({ noShowCount: 1 }) === null);
const menu = [{ serviceId: 'cut', stylistLevel: 'senior', pricePkr: 3000 }];
check('price from menu', e.priceFor(menu, 'cut', 'senior') === 3000);
check('price missing null', e.priceFor(menu, 'cut', 'junior') === null);
check('can message day', e.canMessage({}, 12));
check('cannot message quiet', !e.canMessage({}, 23));
check('cannot message opted out', !e.canMessage({ optedOut: true }, 12));

console.log(`Salon engine tests: ${pass}/${pass + fail} pass`);
process.exit(fail ? 1 : 0);
