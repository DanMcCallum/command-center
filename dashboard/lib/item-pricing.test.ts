import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ebayShippedPrice, quickSalePrice, shelfPrice, suggestItemPrice } from './item-pricing';

test('quickSalePrice rounds up to a price ending in 5 or 9', () => {
  assert.equal(quickSalePrice(187.5), 189);
  assert.equal(quickSalePrice(375), 375);
  assert.equal(quickSalePrice(228.75), 229);
  assert.equal(quickSalePrice(230), 235);
  assert.equal(quickSalePrice(12.2), 13);
  assert.equal(quickSalePrice(0), 0);
});

test('Breville: the sale price is 75% of the nightly median', () => {
  const s = suggestItemPrice({ median: 250, compCount: 7, match: 'exact', paidUsd: 80 });
  assert.equal(s.listPrice, 189);
  // 189 * 0.864 - 0.40 = 162.896; minus 80 = 82.896 (44% of 189)
  assert.ok(Math.abs(s.expectedEbayNet! - 162.896) < 0.01, `net ${s.expectedEbayNet}`);
  assert.ok(Math.abs(s.expectedEbayProfit! - 82.896) < 0.01);
  assert.ok(Math.abs(s.expectedLocalProfit! - 109) < 0.01);
  assert.equal(s.confidence, 'high');
  assert.equal(s.warnings.length, 0);
  assert.ok(s.basis[0].includes('75% of the eBay sold median'));
});

test('shelfPrice rounds down to a 5 and off a round ten', () => {
  assert.equal(shelfPrice(431), 429);
  assert.equal(shelfPrice(386.8), 385);
  assert.equal(shelfPrice(400), 399);
  assert.equal(shelfPrice(12.7), 12);
  assert.equal(shelfPrice(0), 0);
});

test('Marsail sofa: a share of 1 keeps the full median at a shelf price', () => {
  const s = suggestItemPrice({ median: 479.04, compCount: 5, match: 'loose', paidUsd: 120.75 }, { salePriceShare: 1 });
  assert.equal(s.listPrice, 475);
  // 475 * 0.864 - 0.40 = 410.00; minus 120.75 = 289.25
  assert.ok(Math.abs(s.expectedEbayNet! - 410.0) < 0.01, `net ${s.expectedEbayNet}`);
  assert.ok(Math.abs(s.expectedEbayProfit! - 289.25) < 0.01);
  assert.ok(Math.abs(s.expectedLocalProfit! - 354.25) < 0.01);
  assert.equal(s.confidence, 'low');
  assert.equal(s.warnings.length, 0);
});

test('exact match with many comps is high confidence', () => {
  const s = suggestItemPrice({ median: 200, compCount: 8, match: 'exact', paidUsd: 60 });
  assert.equal(s.listPrice, 155);
  assert.equal(s.confidence, 'high');
});

test('warns when the margin is under the bid rule target', () => {
  // 155 * 0.864 - 0.4 = 133.52; paid 100 -> profit 33.52, margin 22% < 40%
  const s = suggestItemPrice({ median: 200, compCount: 5, match: 'exact', paidUsd: 100 });
  assert.ok(s.warnings.some(w => w.includes('under the 40%')));
});

test('warns when the price does not cover the cost after fees', () => {
  const s = suggestItemPrice({ median: 100, compCount: 5, match: 'exact', paidUsd: 95 });
  assert.ok(s.warnings.some(w => w.includes('does not cover')));
});

test('no comps gives no price', () => {
  const s = suggestItemPrice({ median: null, paidUsd: 50 });
  assert.equal(s.listPrice, null);
  assert.equal(s.confidence, 'none');
  assert.ok(s.warnings[0].includes('no eBay sold comps'));
});

test('without the price paid it still prices and asks for it', () => {
  const s = suggestItemPrice({ median: 250, compCount: 4, match: 'exact', paidUsd: null });
  assert.equal(s.listPrice, 189);
  assert.equal(s.expectedEbayProfit, null);
  assert.ok(s.basis.some(b => b.includes('Enter the price paid')));
});

test('ebayShippedPrice grosses the local price up for the fee and free shipping', () => {
  // (385 + 10 + 0.40) / 0.864 = 457.64 -> 459; net 459 * 0.864 - 0.40 - 10 = 386.18
  const suunto = ebayShippedPrice(385, 10)!;
  assert.equal(suunto.price, 459);
  assert.ok(Math.abs(suunto.expectedNet - 386.176) < 0.01, `net ${suunto.expectedNet}`);
  assert.ok(suunto.expectedNet >= 385);
  assert.equal(ebayShippedPrice(229, 9)!.price, 279);
  assert.equal(ebayShippedPrice(105, 16)!.price, 145);
  assert.equal(ebayShippedPrice(0, 10), null);
});
