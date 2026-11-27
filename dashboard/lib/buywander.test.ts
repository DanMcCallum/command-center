import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  hasPricedFind,
  idsToRemember,
  median,
  ntfyMessage,
  pruneSeen,
  DEFAULT_BID_RULE,
  scoreFind,
  screenFinds,
  sortFinds,
  suggestedMaxBid,
  validateAgentOutput,
  type BuywanderAgentOutput,
  type BuywanderFind,
} from './buywander';

const find = (over: Partial<BuywanderFind> = {}): BuywanderFind => ({
  auction_id: 'a1',
  url: 'https://buywander.com/auctions?auctionId=a1',
  title: 'UPPAbaby Cruz V3 Stroller',
  retail_value: 899.99,
  current_bid: 51,
  ends_at: '2026-11-10T02:02:00+00:00',
  condition: 'AppearsNew',
  category: 'Strollers & Car Seats',
  ebay: { median_sold: 650, comp_count: 4, search_url: 'https://www.ebay.com/sch/i.html?_nkw=x&LH_Sold=1' },
  ...over,
});

const output = (over: Partial<BuywanderAgentOutput> = {}): BuywanderAgentOutput => ({
  scanned_at: '2026-11-08T23:00:00Z',
  location: 'Salt Lake City',
  scanned_ids: ['a1', 'a2'],
  finds: [find()],
  ...over,
});

test('median handles empty, odd and even lists', () => {
  assert.equal(median([]), null);
  assert.equal(median([5]), 5);
  assert.equal(median([3, 1, 2]), 2);
  assert.equal(median([1, 2, 3, 4]), 2.5);
});

const FREE = { ebay_fee_rate: 0, target_margin: 0, buyer_cost_rate: 0, shipping_multiplier: 1, default_shipping: 0 };

test('suggestedMaxBid applies fee, margin and pickup cost, floored, ignoring shipping', () => {
  // sale price 650 * 0.75 = 487.5; * 0.864 = 421.2 net; * 0.6 = 252.72; / 1.2357 = 204.52 -> 204
  assert.equal(suggestedMaxBid(650), 204);
  // FREE has no sale_price_share (like runs stored before 2026-11-19): the full median
  assert.equal(suggestedMaxBid(650, FREE), 650);
  assert.equal(suggestedMaxBid(10, { ...FREE, target_margin: 0.95 }), 0);
});

test('scoreFind prices shipping from the size string without touching the max bid', () => {
  // 37.5 x 22.8 x 40 in, 25.5 lb actual; dim weight 37.5*22.8*40/139 = 246 lb -> freight? L+G = 37.5+2*(22.8+40) = 163 < 165, 246 lb > 150 -> freight
  const stroller = scoreFind(find({ size_description: 'L: 95.3 cm x W: 57.9 cm x H: 101.6 cm, Weight: 11.567 kg' }));
  assert.equal(stroller.shipping_est, null);
  assert.match(stroller.shipping_note!, /freight/);
  assert.equal(stroller.max_bid, 204);
  // 20 x 12 x 8 in, 9 lb: dim 13.8 -> 14 lb billable -> 25.8 -> $26
  const box = scoreFind(find({ size_description: 'L: 20 in x W: 12 in x H: 8 in, Weight: 9 lbs' }));
  assert.equal(box.shipping_est, 26);
  assert.match(box.shipping_note!, /14 lb billable \(dimensional\)/);
  assert.equal(box.max_bid, 204);
  const none = scoreFind(find({ size_description: 'A49' }));
  assert.equal(none.shipping_est, 20);
  assert.match(none.shipping_note!, /assuming \$20/);
});

test('scoreFind computes spread, margin and max bid, null without comps', () => {
  const scored = scoreFind(find());
  assert.equal(scored.spread, 586.98); // 650 - 51 * 1.2357
  assert.equal(scored.margin, 0.9);
  assert.equal(scored.shipping_est, 20);
  assert.equal(scored.max_bid, 204);
  const none = scoreFind(find({ ebay: { median_sold: null, comp_count: 0, search_url: '' } }));
  assert.equal(none.spread, null);
  assert.equal(none.margin, null);
  assert.equal(none.max_bid, null);
});

test('sortFinds puts the easiest to sell first, then the most profit, comp-less finds last', () => {
  const e = (median_sold: number | null, units_sold: number) => ({ median_sold, comp_count: median_sold ? 2 : 0, units_sold, search_url: '' });
  const slowRich = scoreFind(find({ auction_id: 'slowRich', ebay: e(900, 1) }));
  const fastPoor = scoreFind(find({ auction_id: 'fastPoor', ebay: e(300, 40) }));
  const fastRich = scoreFind(find({ auction_id: 'fastRich', ebay: e(500, 12) }));
  const steady = scoreFind(find({ auction_id: 'steady', ebay: e(900, 5) }));
  const none = scoreFind(find({ auction_id: 'none', ebay: e(null, 0) }));
  assert.deepEqual(sortFinds([slowRich, none, fastPoor, steady, fastRich]).map(f => f.auction_id), ['fastRich', 'fastPoor', 'steady', 'slowRich', 'none']);
});

test('scoreFind grades sell speed from units sold and drops a grade for bulky or freight lots', () => {
  const e = (units_sold?: number) => ({ median_sold: 650, comp_count: 4, units_sold, search_url: '' });
  assert.equal(scoreFind(find({ ebay: e(10) })).sell_speed, 'fast');
  assert.equal(scoreFind(find({ ebay: e(9) })).sell_speed, 'steady');
  assert.equal(scoreFind(find({ ebay: e(2) })).sell_speed, 'slow');
  assert.equal(scoreFind(find({ ebay: e(10), bulky: true })).sell_speed, 'steady');
  assert.equal(scoreFind(find({ ebay: e(2), bulky: true })).sell_speed, 'slow');
  // freight by size: 246 lb dimensional weight
  assert.equal(scoreFind(find({ ebay: e(50), size_description: 'L: 95.3 cm x W: 57.9 cm x H: 101.6 cm, Weight: 11.567 kg' })).sell_speed, 'steady');
  // runs before units_sold: the listing count stands in
  assert.equal(scoreFind(find({ ebay: e(undefined) })).sell_speed, 'steady');
  // 650 * 0.75 * 0.864 = 421.20 net, less 51 * 1.2357 = 63.02
  assert.equal(scoreFind(find({ ebay: e(10) })).profit_est, 358.18);
  assert.equal(scoreFind(find({ ebay: { median_sold: null, comp_count: 0, search_url: '' } })).profit_est, null);
});

test('pruneSeen drops ids older than the TTL and keeps unparseable dates', () => {
  const now = new Date('2026-11-08T00:00:00Z');
  const seen = pruneSeen(
    { old: '2026-09-01T00:00:00Z', fresh: '2026-11-07T00:00:00Z', weird: 'not a date' },
    now,
  );
  assert.deepEqual(Object.keys(seen).sort(), ['fresh', 'weird']);
});

test('validateAgentOutput accepts a good payload and names the bad field', () => {
  assert.equal(validateAgentOutput(output()), null);
  assert.equal(validateAgentOutput('nope'), 'body must be an object');
  assert.equal(validateAgentOutput(output({ scanned_ids: [1] as unknown as string[] })), 'scanned_ids must be an array of strings');
  assert.match(validateAgentOutput(output({ finds: [find({ retail_value: '9' as unknown as number })] }))!, /retail_value/);
  assert.match(validateAgentOutput(output({ finds: [find({ ebay: { median_sold: 'x' as unknown as number, comp_count: 1, search_url: '' } })] }))!, /median_sold/);
  assert.match(validateAgentOutput(output({ finds: [find({ ebay: { median_sold: 1, comp_count: 1, search_url: '', match: 'fuzzy' as 'loose' } })] }))!, /match/);
  assert.equal(validateAgentOutput(output({ finds: [find({ ebay: { median_sold: 1, comp_count: 1, search_url: '', match: 'loose' } })] })), null);
  assert.equal(validateAgentOutput(output({ skipped: [{ auction_id: 's', url: '', title: 't', retail_value: 500, reason: 'pallet' }] })), null);
});

test('ntfyMessage leads with the count and lists finds easiest to sell first', () => {
  const low = find({ auction_id: 'low', title: 'Salt Cell Chlorine Generator Replacement Fit for Pentair Intellichlor', current_bid: 0, ebay: { median_sold: 275, comp_count: 10, search_url: '' } });
  const none = find({ auction_id: 'none', title: 'Kingston valve', ebay: { median_sold: null, comp_count: 0, search_url: '' } });
  const msg = ntfyMessage(output({ finds: [low, none, find()] }), 'https://dash.example/');
  assert.equal(msg.title, 'BuyWander Salt Lake City: 3 new lots over $400');
  const lines = msg.body.split('\n');
  // the salt cell has 10 comps standing in for units (fast); the stroller has 4 (steady)
  assert.match(lines[0], /^Salt Cell Chlorine Generator Replacement Fit fo…: fast, profit \$178; eBay \$275 vs bid \$0, max bid \$86$/);
  assert.match(lines[1], /^UPPAbaby Cruz V3 Stroller: steady, profit \$358; eBay \$650 vs bid \$51, max bid \$204$/);
  assert.equal(lines[2], '1 more with no eBay comps');
  assert.equal(msg.click, 'https://dash.example/deals');
  assert.equal(msg.priority, 4);
  assert.deepEqual(msg.tags, ['moneybag']);
});

test('ntfyMessage uses normal priority for thin margins and singular wording', () => {
  const msg = ntfyMessage(output({ finds: [find({ ebay: { median_sold: 60, comp_count: 3, search_url: '' } })] }));
  assert.equal(msg.title, 'BuyWander Salt Lake City: 1 new lot over $400');
  assert.equal(msg.priority, 3);
  assert.equal(msg.click, 'https://dashboard.ownaloha.land/deals');
});

test('idsToRemember keeps priced and skipped-for-cause lots, not over-max or no-comp ones', () => {
  const ids = idsToRemember(
    output({
      scanned_ids: ['a1', 'p1', 'n1', 'c1', 'x1'],
      finds: [find({ auction_id: 'p1' }), find({ auction_id: 'n1', ebay: { median_sold: null, comp_count: 0, search_url: '' } })],
      skipped: [
        { auction_id: 'c1', url: '', title: 'pallet', retail_value: 400, reason: 'mixed pallet' },
        { auction_id: 'x1', url: '', title: 'later', retail_value: 500, reason: 'Over max' },
      ],
    }),
  );
  assert.deepEqual(ids.sort(), ['c1', 'p1']);
});

test('hasPricedFind is false when eBay priced nothing, true with one priced find', () => {
  const blocked = find({ auction_id: 'n1', ebay: { median_sold: null, comp_count: 0, search_url: '' } });
  assert.equal(hasPricedFind(output({ finds: [] })), false);
  assert.equal(hasPricedFind(output({ finds: [blocked, blocked] })), false);
  assert.equal(hasPricedFind(output({ finds: [blocked, find()] })), true);
});

test('scoreFind uses a lot’s own buyer cost for the max bid (ATX premium plus tax)', () => {
  const bw = scoreFind(find({}));
  const atx = scoreFind(find({ source: 'atx_ogden', buyer_cost_rate: 0.2334 }));
  assert.ok((atx.max_bid ?? 0) >= (bw.max_bid ?? 0)); // nearly the same charge: 1.2334 against 1.2357
  assert.equal(scoreFind(find({ buyer_cost_rate: 0.5 })).spread, 650 - 51 * 1.5);
  const med = find({}).ebay.median_sold as number;
  assert.equal(atx.max_bid, suggestedMaxBid(med, { ...DEFAULT_BID_RULE, buyer_cost_rate: 0.2334 }));
});

test('screenFinds keeps priced lots still under the max bid and settles the rest', () => {
  const ebay = find().ebay;
  const scored = [
    find({ auction_id: 'good' }),                                   // bid 51, max 204
    find({ auction_id: 'overbid', current_bid: 205 }),
    find({ auction_id: 'at-max', current_bid: 204 }),
    find({ auction_id: 'nocomp', ebay: { ...ebay, median_sold: null, comp_count: 0, note: 'no sold results' } }),
    find({ auction_id: 'blocked', ebay: { ...ebay, median_sold: null, comp_count: 0, note: 'ebay blocked' } }),
  ].map(f => scoreFind(f));
  const out = screenFinds(scored, [{ auction_id: 'pallet', url: 'u', title: 't', retail_value: 500, reason: 'variety pack' }]);
  assert.deepEqual(out.finds.map(f => f.auction_id), ['good', 'at-max']);
  assert.deepEqual(out.skipped.map(s => s.auction_id), ['pallet', 'overbid', 'nocomp']);
  assert.match(out.skipped[1].reason, /^bid \$205 is already over the max bid \$204/);
  assert.equal(out.skipped[2].reason, 'no eBay sold comps');
  // the blocked lot is neither shown nor settled, so the next run retries it
  const remembered = idsToRemember({ ...output(), ...out });
  assert.deepEqual(remembered.sort(), ['at-max', 'good', 'nocomp', 'overbid', 'pallet']);
});

test('screenFinds drops lots that would net under the profit floor at the current bid', () => {
  const e = (median_sold: number) => ({ median_sold, comp_count: 3, search_url: '' });
  // 200 * 0.75 * 0.864 = 129.60 net: bid 20 costs 24.71 -> 104.89; bid 30 costs 37.07 -> 92.53
  const scored = [find({ auction_id: 'ok', current_bid: 20, ebay: e(200) }), find({ auction_id: 'thin', current_bid: 30, ebay: e(200) })].map(f => scoreFind(f));
  const out = screenFinds(scored, []);
  assert.deepEqual(out.finds.map(f => f.auction_id), ['ok']);
  assert.match(out.skipped[0].reason, /^profit \$93 at the current bid is under the \$100 floor/);
  assert.equal(screenFinds(scored, [], { ...DEFAULT_BID_RULE, min_profit: 0 }).finds.length, 2);
});

test('screenFinds drops slow sellers unless the rule allows them', () => {
  const e = (units_sold: number) => ({ median_sold: 650, comp_count: 2, units_sold, search_url: '' });
  const scored = [find({ auction_id: 'steady', ebay: e(3) }), find({ auction_id: 'slow', ebay: e(2) }), find({ auction_id: 'bulkySteady', ebay: e(9), bulky: true })].map(f => scoreFind(f));
  const out = screenFinds(scored, []);
  assert.deepEqual(out.finds.map(f => f.auction_id), ['steady']);
  assert.match(out.skipped[0].reason, /^sells slowly: 2 sold on eBay in 90 days \(eBay \$650, profit \$358\)$/);
  assert.match(out.skipped[1].reason, /^sells slowly: 9 sold on eBay in 90 days, local pickup only/);
  assert.equal(screenFinds(scored, [], { ...DEFAULT_BID_RULE, skip_slow: false }).finds.length, 3);
});
