/**
 * BuyWander scan types and display formatting. Browser-safe: no node imports,
 * so client components (app/deals) can use it. Storage and email live in
 * ./buywander.ts, which re-exports everything here.
 */

export interface BuywanderEbayComps {
  /** Median sold price of the matching comps, null when none matched. */
  median_sold: number | null;
  comp_count: number;
  /**
   * exact: same model. loose: same brand and product type after a second,
   * broader search (model, size, colour dropped). none: nothing matched.
   * Absent on runs before 2026-11-08 evening.
   */
  match?: 'exact' | 'loose' | 'none';
  /**
   * Units sold in the last 90 days across the comps kept (Terapeak's "Total
   * sold" summed over those rows): how fast this product moves. Absent on
   * runs before 2026-11-27, where comp_count (listings) stands in.
   */
  units_sold?: number;
  /** Most recent "Date last sold" among the comps kept, YYYY-MM-DD. */
  last_sold?: string;
  /** The eBay sold-items search the agent used (the broader one for loose). */
  search_url: string;
  /** Free text: what matched, why it was skipped, etc. */
  note?: string;
}

/** One lot the agent scored. Written by the agent, enriched by the server. */
export interface BuywanderFind {
  auction_id: string;
  url: string;
  title: string;
  retail_value: number;
  /** Current winning bid in dollars, 0 when there are no bids. */
  current_bid: number;
  ends_at: string;
  condition: string;
  category: string;
  bwsku?: string;
  /** BuyWander's size string, e.g. "L: 95.3 cm x W: 57.9 cm x H: 101.6 cm, Weight: 11.567 kg". */
  size_description?: string | null;
  ebay: BuywanderEbayComps;
  /**
   * Where the lot is sold. Absent means BuyWander; 'atx_ogden' and 'atx_slc'
   * are the ATX Auctions houses on HiBid (workers/buywander/atx.py), whose ids
   * start with "atx-".
   */
  source?: string;
  /**
   * Added to the hammer price at this lot's auction house when it differs
   * from the run's bid rule (ATX: 15% buyer's premium plus sales tax, 0.2334).
   * max_bid uses it in place of the rule's buyer_cost_rate.
   */
  buyer_cost_rate?: number;
  /**
   * True when the agent judged the item too big or heavy for a parcel
   * (treadmill, sofa, appliance), for lots with no size to estimate from.
   * Such an item only sells locally, so it drops one sell-speed grade.
   */
  bulky?: boolean;
  /**
   * How easily the lot should resell, from units sold in 90 days: fast (10 or
   * more), steady (3 to 9), slow (under 3); one grade lower for a freight or
   * bulky item. Null without comps. Server-computed; the list sorts on it.
   */
  sell_speed?: SellSpeed | null;
  /**
   * Expected profit at the current bid: the planned sale price (the rule's
   * share of the median) net of eBay fees, less the bid at its all-in cost.
   * Null without comps. Server-computed.
   */
  profit_est?: number | null;
  /**
   * eBay median minus what the current bid would cost all-in (bid plus the
   * buyer's premium and sales tax); null without comps. Server-computed.
   * Runs stored before 2026-11-27 subtracted the bare bid.
   */
  spread?: number | null;
  /** spread / median, 0..1; null without comps. Server-computed. */
  margin?: number | null;
  /**
   * Suggested maximum bid: the planned sale price (sale_price_share of the
   * eBay median) net of eBay fees, less the target
   * margin, divided by the buyer-side cost rate (tax, premium). Shipping is
   * not subtracted (the lot may sell locally). Null without comps.
   * Server-computed from the run's bid_rule.
   */
  max_bid?: number | null;
  /** Estimated UPS Ground cost to ship it to a buyer; the rule's default when the lot has no dimensions. Server-computed. */
  shipping_est?: number | null;
  /** How shipping_est was reached (billable weight, surcharges, default). */
  shipping_note?: string;
}

export type SellSpeed = 'fast' | 'steady' | 'slow';
/** Fastest first; the order finds are sorted in. */
export const SELL_SPEEDS: SellSpeed[] = ['fast', 'steady', 'slow'];
/** Units sold in 90 days at or above which a product counts as fast / steady. */
export const FAST_UNITS = 10;
export const STEADY_UNITS = 3;

/** The inputs behind max_bid, stored on the run so the page can explain it. */
export interface BuywanderBidRule {
  /**
   * Planned asking price as a share of the eBay sold median, e.g. 0.75. The
   * item ad builder lists at this share, so the bid is sized against it.
   * Runs stored before 2026-11-19 have no value and mean 1 (the full median).
   */
  sale_price_share?: number;
  /** eBay final value fee as a fraction of the sale, e.g. 0.136. */
  ebay_fee_rate: number;
  /** Profit kept as a fraction of net resale, e.g. 0.4. */
  target_margin: number;
  /**
   * Added to the hammer price at BuyWander: the 15% buyer's premium, then
   * 7.45% sales tax on bid plus premium, 0.2357 in all (every order through
   * 2026-11-22 came to 1.2357 times the bid). Rules stored before 2026-11-27
   * carry 0.0725, which left the premium out.
   */
  buyer_cost_rate: number;
  /** Scales the UPS table (1 = table as is); use to tune toward real invoices. */
  shipping_multiplier: number;
  /** Dollars assumed when a lot has no dimensions. */
  default_shipping: number;
  /**
   * A lot is only listed when its expected profit at the current bid is at
   * least this many dollars (operator decision 2026-11-27: $100). Rules
   * stored before that have none, meaning no floor.
   */
  min_profit?: number;
  /**
   * When true a lot graded "slow" (under 3 units sold in 90 days, or a
   * freight-sized item under 10) is not listed (operator decision
   * 2026-11-27). Rules stored before that have none, meaning slow lots show.
   */
  skip_slow?: boolean;
}

/** Share of the eBay sold median that item ads ask (operator decision 2026-11-19). */
export const DEFAULT_SALE_PRICE_SHARE = 0.75;

/** BuyWander's buyer cost on top of the bid: 1.15 premium x 1.0745 tax - 1. */
export const BUYWANDER_BUYER_COST_RATE = 0.2357;

export const DEFAULT_BID_RULE: BuywanderBidRule = {
  sale_price_share: DEFAULT_SALE_PRICE_SHARE,
  ebay_fee_rate: 0.136,
  target_margin: 0.4,
  buyer_cost_rate: BUYWANDER_BUYER_COST_RATE,
  shipping_multiplier: 1,
  default_shipping: 20,
  min_profit: 100,
  skip_slow: true,
};

export interface BuywanderSkipped {
  auction_id: string;
  url: string;
  title: string;
  retail_value: number;
  reason: string;
}

/** The JSON the agent writes; `POST /api/buywander/runs` accepts this. */
export interface BuywanderAgentOutput {
  scanned_at: string;
  location: string;
  /** Every auction id at or above the retail floor the agent saw this run. */
  scanned_ids: string[];
  finds: BuywanderFind[];
  skipped?: BuywanderSkipped[];
  /** Anything the agent wants the operator to know (blocks, errors). */
  notes?: string;
}

export interface BuywanderRun extends BuywanderAgentOutput {
  id: string;
  received_at: string;
  /** How many of scanned_ids were new to this run. */
  new_count: number;
  /** Rule used for max_bid on this run's finds. */
  bid_rule?: BuywanderBidRule;
  /** Result of the ntfy push for this run (nothing is pushed when there are no finds). */
  notify: BuywanderNotify;
  /** Runs stored before the switch from email to ntfy (2026-11-08) carry this instead. */
  email?: { sent: boolean; to: string | null; error: string | null };
}

export interface BuywanderNotify {
  sent: boolean;
  channel: 'ntfy';
  error: string | null;
}

export type BuywanderSeen = Record<string, string>; // auction id -> first seen ISO

/**
 * BuyWander's settled `finalAmount` already carries the 15% premium (AISIN
 * lot: bid 131, finalAmount 150.65), so only the 7.45% sales tax is added to
 * reach the total paid.
 */
export const BUYWANDER_TAX_ON_FINAL = 0.0745;

/** Buyer cost rate for one lot: its own (another auction house) or the rule's. */
export function buyerCostRate(find: Pick<BuywanderFind, 'buyer_cost_rate'>, rule: Pick<BuywanderBidRule, 'buyer_cost_rate'> = DEFAULT_BID_RULE): number {
  return typeof find.buyer_cost_rate === 'number' ? find.buyer_cost_rate : rule.buyer_cost_rate;
}

/** What a winning bid costs once the premium and sales tax are added, to the cent. */
export function allInCost(bid: number, rate: number): number {
  return Math.round(bid * (1 + rate) * 100) / 100;
}

// --- Display formatting ------------------------------------------------------

export function fmtMoney(n: number | null | undefined): string {
  if (n === null || n === undefined || Number.isNaN(n)) return '';
  return n.toLocaleString('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });
}

export function fmtPct(n: number | null | undefined): string {
  if (n === null || n === undefined || Number.isNaN(n)) return '';
  return `${Math.round(n * 100)}%`;
}

export function fmtEnds(iso: string, timeZone = 'America/Denver'): string {
  const t = Date.parse(iso);
  if (Number.isNaN(t)) return iso;
  return new Date(t).toLocaleString('en-US', {
    timeZone,
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  });
}

/** Turns BuyWander's enum-ish condition into words. */
export function fmtCondition(c: string): string {
  return c.replace(/([a-z])([A-Z])/g, '$1 $2');
}

/**
 * A lot the operator won. Lot fields are copied from the find at purchase
 * time so the record outlives the run (runs roll off after MAX_RUNS).
 * Stored in data/buywander-purchases.json, newest first.
 */
export interface BuywanderPurchase {
  auction_id: string;
  /** Run the lot was copied from; null when recorded without one. */
  run_id: string | null;
  purchased_at: string;
  /** Total paid in dollars (bid plus buyer's premium and sales tax); null when the operator skipped the prompt. */
  paid_usd: number | null;
  title: string;
  url: string;
  bwsku: string | null;
  category: string | null;
  condition: string | null;
  retail_value: number | null;
  size_description: string | null;
  ebay: BuywanderEbayComps | null;
  shipping_est: number | null;
  notes: string;
  /** Ad-builder task created for this lot, once there is one. */
  task_id: string | null;
  /**
   * BuyWander order id from Winning auctions or the order email. Proof the
   * operator actually won the lot; the item poster refuses to post without
   * it unless `confirmed` is set.
   */
  order_id?: string | null;
  /** True when the operator recorded the win themselves (the Bought button). */
  confirmed?: boolean;
}
