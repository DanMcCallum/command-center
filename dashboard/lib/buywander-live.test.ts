import { test } from 'node:test';
import assert from 'node:assert/strict';
import { buywanderBid, liveFind } from './buywander-live';
import type { BuywanderFind } from './buywander-types';

const NOW = Date.parse('2026-11-27T12:00:00Z');
const find = (over: Partial<BuywanderFind> = {}): BuywanderFind => ({
  auction_id: 'a1', url: 'u', title: 't', retail_value: 900, current_bid: 51,
  ends_at: '2026-11-29T02:00:00Z', condition: 'New', category: 'c',
  ebay: { median_sold: 650, comp_count: 4, units_sold: 12, search_url: '' }, // max bid 204
  ...over,
});

test('buywanderBid takes the premium back out of finalAmount', () => {
  assert.equal(buywanderBid({ finalAmount: 231.15 }), 201);
  assert.equal(buywanderBid({ finalAmount: 0, winningBid: { amount: 40 } }), 40);
  assert.equal(buywanderBid({ computedBidHistory: [] }), 0);
  assert.equal(buywanderBid({}), null);
});

test('liveFind re-scores at the standing bid and says when a lot has dropped out', () => {
  const ok = liveFind(find(), { current_bid: 100, closed: false }, undefined, NOW);
  assert.equal(ok.state, 'ok');
  assert.equal(ok.profit_est, 297.63); // 421.20 - 100 * 1.2357
  assert.equal(liveFind(find(), { current_bid: 204, closed: false }, undefined, NOW).state, 'ok');
  assert.equal(liveFind(find(), { current_bid: 205, closed: false }, undefined, NOW).state, 'over_max');
  // median 200: max bid 62, but a $30 bid already nets under $100
  const thin = find({ ebay: { median_sold: 200, comp_count: 3, search_url: '' } });
  assert.equal(liveFind(thin, { current_bid: 30, closed: false }, undefined, NOW).state, 'low_profit');
  assert.equal(liveFind(find(), { current_bid: 60, closed: true }, undefined, NOW).state, 'ended');
  assert.equal(liveFind(find({ ends_at: '2026-11-26T02:00:00Z' }), undefined, undefined, NOW).state, 'ended');
  // a failed lookup leaves the scan's numbers alone
  assert.deepEqual(liveFind(find(), undefined, undefined, NOW), { state: 'unknown', current_bid: null, profit_est: null });
  // an ATX lot's own buyer cost carries through
  assert.equal(liveFind(find({ buyer_cost_rate: 0.5 }), { current_bid: 100, closed: false }, undefined, NOW).profit_est, 271.2);
});
