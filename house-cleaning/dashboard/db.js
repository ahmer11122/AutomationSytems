'use strict';
/**
 * SQLite layer — Node 24 built-in `node:sqlite`, zero dependencies.
 * Tables mirror the n8n House Cleaning Revenue Recovery workflow:
 * leads (intake), quotes (instant estimate), followups (Day 1/3/7),
 * reviews (post-job request), events (audit trail).
 */
const { DatabaseSync } = require('node:sqlite');
const path = require('node:path');

const DB_PATH = process.env.DB_PATH || path.join(__dirname, 'data.db');
const db = new DatabaseSync(DB_PATH);

db.exec(`
  PRAGMA journal_mode = WAL;
  PRAGMA foreign_keys = ON;
  CREATE TABLE IF NOT EXISTS leads (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'form',          -- missed_call | form | whatsapp | google
    intent TEXT NOT NULL DEFAULT 'quote',          -- quote | recurring | reschedule | complaint
    priority TEXT NOT NULL DEFAULT 'WARM',         -- HOT | WARM | OWNER
    status TEXT NOT NULL DEFAULT 'new',            -- new | quoted | booked | completed | lost | opted_out
    bedrooms INTEGER, bathrooms INTEGER,
    frequency TEXT,                                -- weekly | biweekly | monthly | one_time
    area TEXT, message TEXT, is_sample INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS quotes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lead_id INTEGER NOT NULL REFERENCES leads(id),
    amount REAL NOT NULL, currency TEXT NOT NULL DEFAULT 'AUD',
    bedrooms INTEGER, bathrooms INTEGER, frequency TEXT,
    status TEXT NOT NULL DEFAULT 'sent',           -- sent | accepted | declined | expired
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS followups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lead_id INTEGER NOT NULL REFERENCES leads(id),
    step TEXT NOT NULL,                            -- day1 | day3 | day7 | review | recurring_offer
    due_at TEXT NOT NULL,
    done_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lead_id INTEGER REFERENCES leads(id),
    customer TEXT NOT NULL, rating INTEGER, text TEXT,
    status TEXT NOT NULL DEFAULT 'requested',      -- requested | received
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
  CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lead_id INTEGER, type TEXT NOT NULL, detail TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
  );
`);

// Older DBs: add is_sample if missing (sample leads are labelled Sample in UI).
try { db.exec('ALTER TABLE leads ADD COLUMN is_sample INTEGER NOT NULL DEFAULT 0'); } catch {}

/**
 * Rate card — Australia market average (AUD), researched 2026-12-30
 * (HIREtrades 2026 / Simply Maid Oct 2026, see ../CASE-STUDY.md).
 * Anchored so 3 bed / 2 bath = A$210 one-time, A$189 fortnightly.
 * Replace with the client's own rates at go-live.
 */
const RATES = { base: 90, perBedroom: 25, perBathroom: 22.5,
  frequencyMultiplier: { one_time: 1, monthly: 0.95, biweekly: 0.9, weekly: 0.85 } };

function quoteAmount({ bedrooms, bathrooms, frequency }) {
  if (!bedrooms || !bathrooms) return null; // never invent a price without details
  const mult = RATES.frequencyMultiplier[frequency] ?? 1;
  return Math.round((RATES.base + bedrooms * RATES.perBedroom + bathrooms * RATES.perBathroom) * mult);
}

/** Same scoring logic as the n8n "Classify Intent + Score" node. */
function classify({ source, message = '', frequency }) {
  const m = message.toLowerCase();
  let intent = 'quote';
  if (/\b(complaint|unhappy|terrible|damage|broke|refund)\b/.test(m)) intent = 'complaint';
  else if (/\b(reschedule|move my|change.*(day|time|appointment))\b/.test(m)) intent = 'reschedule';
  else if (/\b(weekly|fortnightly|biweekly|regular|recurring|every week)\b/.test(m) || ['weekly', 'biweekly'].includes(frequency)) intent = 'recurring';
  let priority = 'WARM';
  if (intent === 'complaint') priority = 'OWNER';
  else if (source === 'missed_call' || intent === 'recurring') priority = 'HOT';
  return { intent, priority };
}

function logEvent(leadId, type, detail) {
  db.prepare('INSERT INTO events (lead_id, type, detail) VALUES (?, ?, ?)').run(leadId, type, detail || null);
}

module.exports = { db, RATES, quoteAmount, classify, logEvent };
