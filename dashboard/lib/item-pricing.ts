/**
 * Sale price for resale items (BuyWander lots sold on eBay, Facebook
 * Marketplace and KSL). Browser-safe: no node imports.
 *
 * There is exactly one price, the same on every platform: 75% of the eBay
 * sold median the nightly BuyWander scan found for the product, rounded up to
 * a price ending in 5 or 9 (operator decision 2026-11-19; ads at the full
 * median were selling too slowly). The scan's max bid is sized against the
 * same share (DEFAULT_BID_RULE.sale_price_share), so the bid recommendation
 * and the ad agree.
 *
 * This module also reports what that price means against the price actually
 * paid, using the same bid rule constants: expected net after eBay fees,
 * profit, margin, and a warning when the margin falls under the target the
 * scan assumed.
 */
import { DEFAULT_BID_RULE } from './buywander-types';

export interface PricingInput {
  /** eBay sold median from the nightly scan; null when no comps were found. */
  median: number | null | undefined;
  compCount?: number | null;
  /** "exact" or "loose" (the scan's second, broader search). */
  match?: string | null;
  /** Settled amount paid for the lot, including buyer-side charges. */
  paidUsd: number | null | undefined;
}

export interface PricingOptions {
  ebayFeeRate: number;
  ebayPerOrderFee: number;
  /** Margin the nightly bid rule targeted; below it the panel warns. */
  targetMargin: number;
  /** Share of the eBay sold median to ask, e.g. 0.75. */
  salePriceShare: number;
}

export const DEFAULT_PRICING_OPTIONS: PricingOptions = {
  ebayFeeRate: DEFAULT_BID_RULE.ebay_fee_rate,
  ebayPerOrderFee: 0.4,
  targetMargin: DEFAULT_BID_RULE.target_margin,
  salePriceShare: DEFAULT_BID_RULE.sale_price_share ?? 1,
};

export interface PricingSuggestion {
  /** The one asking price for every platform, or null without comps. */
  listPrice: number | null;
  expectedEbayNet: number | null;
  expectedEbayProfit: number | null;
  expectedEbayMargin: number | null;
  /** Profit on a local cash sale at the same price (no fees). */
  expectedLocalProfit: number | null;
  confidence: 'high' | 'medium' | 'low' | 'none';
  /** One line per step, for the UI panel. */
  basis: string[];
  warnings: string[];
}

function isMoney(n: unknown): n is number {
  return typeof n === 'number' && Number.isFinite(n) && n > 0;
}

/** Down to a multiple of 5, then off a round ten (430 -> 429, 385 stays). */
export function shelfPrice(n: number): number {
  if (!isMoney(n)) return 0;
  if (n < 20) return Math.max(1, Math.floor(n));
  let p = Math.floor(n / 5) * 5;
  if (p % 10 === 0) p -= 1;
  return p;
}

/** Up to the next whole price ending in 5 or 9 (187.5 -> 189, 375 stays, 228.75 -> 229). */
export function quickSalePrice(n: number): number {
  if (!isMoney(n)) return 0;
  let p = Math.max(1, Math.ceil(n - 1e-9));
  if (p < 20) return p;
  while (p % 10 !== 5 && p % 10 !== 9) p += 1;
  return p;
}

export function suggestItemPrice(
  input: PricingInput,
  opts: Partial<PricingOptions> = {},
): PricingSuggestion {
  const o = { ...DEFAULT_PRICING_OPTIONS, ...opts };
  const basis: string[] = [];
  const warnings: string[] = [];
  const paid = isMoney(input.paidUsd) ? input.paidUsd : null;
  const loose = (input.match ?? '').toLowerCase() === 'loose';

  if (!isMoney(input.median)) {
    warnings.push('The nightly scan found no eBay sold comps for this lot, so there is no price to carry over. Enter one by hand.');
    return {
      listPrice: null,
      expectedEbayNet: null,
      expectedEbayProfit: null,
      expectedEbayMargin: null,
      expectedLocalProfit: null,
      confidence: 'none',
      basis,
      warnings,
    };
  }

  const median = input.median;
  const discounted = o.salePriceShare < 1;
  const listPrice = discounted ? quickSalePrice(median * o.salePriceShare) : shelfPrice(median);
  const comps = `${input.compCount ? ` from ${input.compCount} comps` : ''}${loose ? ' (loose match)' : ''}`;
  basis.push(
    discounted
      ? `Sale price $${listPrice}: ${Math.round(o.salePriceShare * 100)}% of the eBay sold median $${median.toFixed(2)}${comps}, the price the nightly scan sized its bid on, rounded up to a price ending in 5 or 9. Same price on every platform.`
      : `Sale price $${listPrice}: the eBay sold median $${median.toFixed(2)}${comps} that the nightly scan recommended on, rounded to a shelf price. Same price on every platform.`,
  );

  const expectedEbayNet = listPrice * (1 - o.ebayFeeRate) - o.ebayPerOrderFee;
  const expectedEbayProfit = paid === null ? null : expectedEbayNet - paid;
  const expectedEbayMargin = expectedEbayProfit === null ? null : expectedEbayProfit / listPrice;
  const expectedLocalProfit = paid === null ? null : listPrice - paid;

  if (paid !== null && expectedEbayProfit !== null && expectedEbayMargin !== null) {
    basis.push(
      `On eBay: net about $${expectedEbayNet.toFixed(2)} after the ${(o.ebayFeeRate * 100).toFixed(1)}% fee and $${o.ebayPerOrderFee.toFixed(2)} order fee, so $${expectedEbayProfit.toFixed(2)} profit on $${paid.toFixed(2)} paid (${Math.round(expectedEbayMargin * 100)}% margin). Local cash sale: $${expectedLocalProfit!.toFixed(2)} profit.`,
    );
    if (expectedEbayProfit <= 0) {
      warnings.push('This price does not cover what you paid after eBay fees. Sell locally or accept a loss.');
    } else if (expectedEbayMargin < o.targetMargin) {
      warnings.push(
        `Margin ${Math.round(expectedEbayMargin * 100)}% is under the ${Math.round(o.targetMargin * 100)}% the nightly bid rule targeted; you paid more than its max bid, or the comps moved.`,
      );
    }
  } else {
    basis.push('Enter the price paid to see the expected profit at this price.');
  }

  const count = input.compCount ?? 0;
  const confidence: PricingSuggestion['confidence'] =
    !loose && count >= 5 ? 'high' : !loose && count >= 3 ? 'medium' : 'low';

  return {
    listPrice,
    expectedEbayNet,
    expectedEbayProfit,
    expectedEbayMargin,
    expectedLocalProfit,
    confidence,
    basis,
    warnings,
  };
}

/**
 * eBay asking price for an item that ships free: the local asking price plus
 * the shipping estimate and the per-order fee, grossed up for the final
 * value fee (which eBay charges on the whole sale), rounded up to a price
 * ending in 5 or 9. The seller then nets about the local price after the fee
 * and the label (operator decision 2026-11-21: eBay listings sit above the
 * 75% local price to cover fees and shipping).
 */
export function ebayShippedPrice(
  localPrice: number,
  shippingEstimate: number,
  opts: Partial<PricingOptions> = {},
): { price: number; expectedNet: number } | null {
  const o = { ...DEFAULT_PRICING_OPTIONS, ...opts };
  if (!isMoney(localPrice) || !(shippingEstimate >= 0) || !(o.ebayFeeRate < 1)) return null;
  const price = quickSalePrice((localPrice + shippingEstimate + o.ebayPerOrderFee) / (1 - o.ebayFeeRate));
  const expectedNet = price * (1 - o.ebayFeeRate) - o.ebayPerOrderFee - shippingEstimate;
  return { price, expectedNet };
}
