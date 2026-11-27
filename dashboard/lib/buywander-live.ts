/**
 * Live bids for the lots on the Deals page. A scan stores the bid it saw;
 * hours later the auction has moved on, so the page asks here for the bid as
 * it stands and re-scores the lot against it. Both lookups are public (no
 * session): BuyWander's by-auction endpoint and HiBid's GraphQL endpoint.
 */
import { BUYWANDER_ORIGIN, isAuctionId, lotUrl } from './buywander-lot';
import { scoreFind } from './buywander';
import { DEFAULT_BID_RULE, type BuywanderBidRule, type BuywanderFind } from './buywander-types';

/** HiBid site each ATX house is asked through (mirrors SOURCES in workers/buywander/atx.py). */
export const HIBID_HOSTS: Record<string, string> = {
  atx_ogden: 'atxauctionsogden.hibid.com',
  atx_slc: 'hibid.com',
};
const ATX_PREFIX = 'atx-';
const TIMEOUT_MS = 15_000;
/** BuyWander's finalAmount is the winning bid plus its 15% buyer's premium. */
const BUYWANDER_PREMIUM = 0.15;

export interface LiveBid {
  /** The bid as it stands, in dollars; null when the lookup failed. */
  current_bid: number | null;
  /** True once bidding has closed. */
  closed: boolean;
}

/**
 * ok: still worth a bid. over_max: the bid has passed the max bid.
 * low_profit: it would now net under the rule's floor. ended: bidding closed.
 * unknown: the live bid could not be read, so the scan's numbers stand.
 */
export type LiveState = 'ok' | 'over_max' | 'low_profit' | 'ended' | 'unknown';

export interface LiveFind {
  state: LiveState;
  current_bid: number | null;
  /** Expected profit at the live bid; null when unknown. */
  profit_est: number | null;
}

function num(v: unknown): number | null {
  return typeof v === 'number' && Number.isFinite(v) ? v : null;
}

/** The standing bid from a BuyWander by-auction response. Pure. */
export function buywanderBid(raw: unknown): number | null {
  const r = (raw && typeof raw === 'object' ? raw : {}) as Record<string, unknown>;
  const withPremium = num(r.finalAmount);
  if (withPremium !== null && withPremium > 0) return Math.round((withPremium / (1 + BUYWANDER_PREMIUM)) * 100) / 100;
  const winning = num(((r.winningBid ?? {}) as Record<string, unknown>).amount);
  if (winning !== null) return winning;
  return Array.isArray(r.computedBidHistory) && r.computedBidHistory.length === 0 ? 0 : null;
}

/** Re-scores a find against its live bid and says whether it still belongs on the list. Pure. */
export function liveFind(find: BuywanderFind, live: LiveBid | undefined, rule: BuywanderBidRule = DEFAULT_BID_RULE, now: number = Date.now()): LiveFind {
  const ended = live?.closed === true || (Number.isFinite(Date.parse(find.ends_at)) && Date.parse(find.ends_at) < now && !live);
  if (!live || live.current_bid === null) {
    return { state: ended ? 'ended' : 'unknown', current_bid: null, profit_est: null };
  }
  const scored = scoreFind({ ...find, current_bid: live.current_bid }, rule);
  const profit = scored.profit_est ?? null;
  let state: LiveState = 'ok';
  if (ended) state = 'ended';
  else if (typeof scored.max_bid === 'number' && live.current_bid > scored.max_bid) state = 'over_max';
  else if (profit !== null && profit < (rule.min_profit ?? 0)) state = 'low_profit';
  return { state, current_bid: live.current_bid, profit_est: profit };
}

async function fetchBuywander(id: string): Promise<LiveBid> {
  const res = await fetch(lotUrl(id), {
    cache: 'no-store',
    headers: { Origin: BUYWANDER_ORIGIN, Accept: 'application/json' },
    signal: AbortSignal.timeout(TIMEOUT_MS),
  });
  if (!res.ok) throw new Error(`BuyWander answered ${res.status}`);
  const raw = (await res.json()) as Record<string, unknown>;
  const end = Date.parse(String(raw.endDate ?? ''));
  return { current_bid: buywanderBid(raw), closed: Number.isFinite(end) && end < Date.now() };
}

const HIBID_QUERY = `query LiveBids($ids: [Int!]) {
  lotSearch(input: {eventItemIds: $ids, countAsView: false}, pageNumber: 1, pageLength: 100, sortDirection: DESC) {
    pagedResults { results { id lotState { highBid isClosed } } }
  }
}`;

async function fetchHibid(host: string, lotIds: number[]): Promise<Map<number, LiveBid>> {
  const res = await fetch(`https://${host}/graphql`, {
    method: 'POST',
    cache: 'no-store',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      Origin: `https://${host}`,
      SITE_SUBDOMAIN: host,
      'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36',
    },
    body: JSON.stringify({ operationName: 'LiveBids', variables: { ids: lotIds }, query: HIBID_QUERY }),
    signal: AbortSignal.timeout(TIMEOUT_MS),
  });
  if (!res.ok) throw new Error(`HiBid answered ${res.status}`);
  const data = (await res.json()) as { data?: { lotSearch?: { pagedResults?: { results?: { id: number; lotState?: { highBid?: number; isClosed?: boolean } }[] } } } };
  const out = new Map<number, LiveBid>();
  for (const r of data.data?.lotSearch?.pagedResults?.results ?? []) {
    out.set(r.id, { current_bid: num(r.lotState?.highBid) ?? 0, closed: r.lotState?.isClosed === true });
  }
  return out;
}

/** Looks up the standing bid for each find. A failed lookup leaves that id out. */
export async function fetchLiveBids(finds: BuywanderFind[]): Promise<Record<string, LiveBid>> {
  const out: Record<string, LiveBid> = {};
  const jobs: Promise<void>[] = [];
  const byHost = new Map<string, number[]>();
  for (const f of finds) {
    if (f.auction_id.startsWith(ATX_PREFIX)) {
      const host = HIBID_HOSTS[f.source ?? ''];
      const lotId = Number(f.auction_id.slice(ATX_PREFIX.length));
      if (host && Number.isInteger(lotId)) byHost.set(host, [...(byHost.get(host) ?? []), lotId]);
    } else if (isAuctionId(f.auction_id)) {
      jobs.push(fetchBuywander(f.auction_id).then(b => { out[f.auction_id] = b; }, () => undefined));
    }
  }
  for (const [host, ids] of byHost) {
    jobs.push(fetchHibid(host, ids).then(found => {
      for (const id of ids) {
        const b = found.get(id);
        if (b) out[`${ATX_PREFIX}${id}`] = b;
      }
    }, () => undefined));
  }
  await Promise.all(jobs);
  return out;
}
