import { NextResponse } from 'next/server';
import { getRuns } from '@/lib/buywander';
import { DEFAULT_BID_RULE } from '@/lib/buywander-types';
import { fetchLiveBids, liveFind, type LiveFind } from '@/lib/buywander-live';

export const dynamic = 'force-dynamic';

const CACHE_MS = 60_000;
const cache = new Map<string, { at: number; body: { checked_at: string; lots: Record<string, LiveFind> } }>();

/**
 * GET /api/buywander/live?run=<run id>: the standing bid for each lot of a
 * stored run and whether it still clears the max bid and the profit floor,
 * re-scored with the run's own bid rule. Answers are reused for a minute so
 * reloading the page does not hammer the auction sites.
 */
export async function GET(request: Request) {
  const runId = new URL(request.url).searchParams.get('run') ?? '';
  const hit = cache.get(runId);
  if (hit && Date.now() - hit.at < CACHE_MS) return NextResponse.json(hit.body);

  const run = (await getRuns()).find(r => r.id === runId);
  if (!run) return NextResponse.json({ error: 'Unknown run' }, { status: 404 });

  const now = Date.now();
  // Lots whose end time has passed are ended without asking; only live ones are looked up.
  const open = run.finds.filter(f => !(Date.parse(f.ends_at) < now));
  const bids = await fetchLiveBids(open);
  const rule = { ...DEFAULT_BID_RULE, ...(run.bid_rule ?? {}) };
  const lots: Record<string, LiveFind> = {};
  for (const f of run.finds) lots[f.auction_id] = liveFind(f, bids[f.auction_id], rule, now);
  const body = { checked_at: new Date(now).toISOString(), lots };
  cache.set(runId, { at: now, body });
  return NextResponse.json(body);
}
